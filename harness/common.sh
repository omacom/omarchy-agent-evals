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
export EVAL_ROOT EVAL_DATA OMARCHY_CLONE CAMPAIGN CAMPAIGN_DIR RUNS_DIR JUDGING_DIR

select_omarchy_source() {
  OMARCHY_SOURCE=$("$EVAL_HARNESS/omarchy-source" "${1:-select}" "$OMARCHY_REV" "$OMARCHY_CLONE" "$CAMPAIGN_DIR" "${OMARCHY_WORKTREE:-}") || return 1
  if [[ $OMARCHY_SOURCE != "null" ]]; then
    if [[ ${1:-} == "check" && ! -d $CAMPAIGN_DIR/omarchy-worktree/tree ]]; then
      OMARCHY_CLONE=$OMARCHY_WORKTREE
    else
      OMARCHY_CLONE=$CAMPAIGN_DIR/omarchy-worktree/tree
    fi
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
