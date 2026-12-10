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
