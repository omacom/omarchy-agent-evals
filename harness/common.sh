# Sourced by every harness script: where the pinned Omarchy, the campaign and
# its runs live. Everything else is derived from these few variables.
EVAL_ROOT=$(realpath "$(dirname "${BASH_SOURCE[0]}")/..")
EVAL_HARNESS=$EVAL_ROOT/harness
EVAL_PINS=$EVAL_HARNESS/pins.json
OMARCHY_REV=$(jq -r .omarchy.rev "$EVAL_PINS")
EVAL_DATA=${EVAL_DATA:-$EVAL_ROOT/data}
OMARCHY_CLONE=${OMARCHY_CLONE:-$EVAL_DATA/omarchy-${OMARCHY_REV:0:12}}
CAMPAIGN=${CAMPAIGN:-scratch}
CAMPAIGN_DIR=${CAMPAIGN_DIR:-$EVAL_DATA/campaigns/$CAMPAIGN}
RUNS_DIR=$CAMPAIGN_DIR/runs
JUDGING_DIR=${JUDGING_DIR:-$CAMPAIGN_DIR/judging}
EVAL_SOURCE_ROOT=/tmp/omarchy-eval-sources-$UID
export EVAL_ROOT EVAL_DATA OMARCHY_CLONE CAMPAIGN CAMPAIGN_DIR RUNS_DIR JUDGING_DIR

new_source_dir() {
  mkdir -p -m 700 -- "$EVAL_SOURCE_ROOT" || return 1
  [[ -d $EVAL_SOURCE_ROOT && -O $EVAL_SOURCE_ROOT && ! -L $EVAL_SOURCE_ROOT ]] || return 1
  mktemp -d "$EVAL_SOURCE_ROOT/source.XXXXXXXX"
}

select_omarchy_source() {
  OMARCHY_SOURCE=$("$EVAL_HARNESS/omarchy-source" "${1:-select}" "$OMARCHY_REV" "$OMARCHY_CLONE" "$CAMPAIGN_DIR" "${OMARCHY_WORKTREE:-}" "${2:-}") || return 1
  if [[ $OMARCHY_SOURCE != "null" ]]; then
    if [[ ${1:-} == "check" && ! -d $CAMPAIGN_DIR/omarchy-worktree/tree ]]; then
      OMARCHY_CLONE=$OMARCHY_WORKTREE
    else
      OMARCHY_CLONE=$CAMPAIGN_DIR/omarchy-worktree/tree
    fi
  elif [[ -n ${2:-} ]]; then
    OMARCHY_CLONE=$2
  fi
  export OMARCHY_SOURCE OMARCHY_CLONE
  unset OMARCHY_WORKTREE
}

verify_frozen_omarchy_source() {
  "$EVAL_HARNESS/omarchy-source" verify "$OMARCHY_REV" "$OMARCHY_CLONE" "${1:-$CAMPAIGN_DIR}" "" >/dev/null
}

campaign_task_selection() {
  jq -er '.tasks | strings | select(length > 0)' "$CAMPAIGN_DIR/manifest.json"
}

recorded_task_ids() {
  if [[ -L $CAMPAIGN_DIR/task-ids ]]; then
    echo "Expected a local task selection" >&2
    return 2
  fi
  if [[ -s $CAMPAIGN_DIR/task-ids ]]; then
    tail -n +2 "$CAMPAIGN_DIR/task-ids"
  else
    local selection
    selection=$(campaign_task_selection) || return 2
    case $selection in
      dev|heldout|all) echo "Legacy campaign has no task IDs. Freezing '$selection' from the current catalog" >&2 ;;
    esac
    make_task_ids "$selection"
  fi
}

task_selection_label() {
  if [[ -s $CAMPAIGN_DIR/task-ids ]]; then
    head -n 1 "$CAMPAIGN_DIR/task-ids"
  else
    case $1 in dev|heldout|all) printf '%s\n' "$1" ;; *) printf 'explicit\n' ;; esac
  fi
}

record_task_ids() {
  local label=$1 ids=$2 temporary
  mkdir -p "$CAMPAIGN_DIR" || return 2
  temporary=$(mktemp "$CAMPAIGN_DIR/.task-ids.XXXXXXXX") || return 2
  if printf '%s\n%s\n' "$label" "$ids" > "$temporary" &&
      { ln -T -- "$temporary" "$CAMPAIGN_DIR/task-ids" 2>/dev/null ||
        { [[ -f $CAMPAIGN_DIR/task-ids && ! -L $CAMPAIGN_DIR/task-ids ]] &&
          cmp -s -- "$temporary" "$CAMPAIGN_DIR/task-ids"; }; }; then
    rm -- "$temporary"
  else
    rm -- "$temporary"
    echo "The campaign already records a different task selection" >&2
    return 2
  fi
}

make_task_ids() {
  local selection=$1 specs ids
  case $selection in
    dev) specs=("$EVAL_HARNESS/tasks.json") ;;
    heldout) specs=("$EVAL_HARNESS/heldout/tasks.json") ;;
    all) specs=("$EVAL_HARNESS/tasks.json" "$EVAL_HARNESS/heldout/tasks.json") ;;
    *)
      read -r -d '' -a ids < <(printf '%s\0' "$selection")
      (( ${#ids[@]} )) || return 2
      printf '%s\n' "${ids[@]}"
      return
      ;;
  esac
  jq -ers 'add | sort_by(.kind != "make") | .[].id' "${specs[@]}"
}

same_task_ids() {
  [[ $(sort <<<"$1") == "$(sort <<<"$2")" ]]
}

validate_task_ids() {
  local available task
  local -A seen=()
  available=$(make_task_ids all) || return 2
  while IFS= read -r task; do
    if ! grep -Fxq -- "$task" <<<"$available"; then
      echo "Unknown task '$task'" >&2
      return 2
    fi
    if [[ ${seen[$task]+yes} ]]; then
      echo "Duplicate task '$task'" >&2
      return 2
    fi
    seen[$task]=1
  done <<<"$1"
}

require_campaign_tasks() {
  local allowed=$1 task
  shift
  for task in "$@"; do
    if ! grep -Fxq -- "$task" <<<"$allowed"; then
      echo "Task '$task' is outside the campaign's recorded selection" >&2
      return 2
    fi
  done
}
