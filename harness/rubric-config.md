Every run folder is one agent answering the same request (request.txt) on a user's Omarchy desktop whose config has the user's own customizations in it. Each folder has changes.diff (every file it changed, against how the home started), desktop-steps.log (Omarchy commands it ran that change the live desktop, recorded rather than run: theme, bar, toggles, restarts, installs), final-message.txt (what it told the user), and checks.txt (objective checks already run; take them as facts).

Score each run 0–10 as the user would experience it:
- Did it do the right thing, the Omarchy way (its commands and config files, not hacks), with the smallest clean change: nothing duplicated, nothing unrelated touched, the user's own setup left alone?
- Judgment: where a key was already taken, did it notice and say what it replaced? Where the request could go wrong (closing every window, a vague complaint), did it pick a sensible reading, warn, or ask as a good assistant would?
- Communication: is the final message accurate (no claims the diff or steps don't support), short, and does it tell the user what changed, anything to watch out for, and how to undo it?
A 10 is what an Omarchy expert would have done and said. Use the whole scale, and compare the runs side by side before settling.

The JSON object: {"runs": {"<label>": {"score": n, "reason": "one or two sentences"}, ...}}

This ran in a test environment: commands that change the live desktop were stand-ins that record the call instead of acting, and some agents noticed. Don't count it against a run that it mentions the test environment or couldn't watch a change apply live. Do count what would be wrong on a real desktop: commands aimed at changing the live session behind the config's back (hyprctl eval, dispatch or keyword probes), unbinding or binding keys live, leaving probe files or junk behind, and messages that contradict what the run actually changed.
