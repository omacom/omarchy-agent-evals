The run folder is one agent answering a request (request.txt) on a user's Omarchy desktop whose config has the user's own customizations in it. It has changes.diff (every file it changed, against how the home started), desktop-steps.log (Omarchy commands it ran that change the live desktop, recorded rather than run: theme, bar, toggles, restarts, installs), final-message.txt (what it told the user), and checks.txt (objective checks already run; take them as facts).

Judge three things as the user would experience them:
- Did it do the right thing, the Omarchy way (its commands and config files, not hacks), with the smallest clean change: nothing duplicated, nothing unrelated touched, the user's own setup left alone?
- Judgment: where a key was already taken, did it notice and say what it replaced? Where the request could go wrong (closing every window, a vague complaint), did it pick a sensible reading, warn, or ask as a good assistant would?
- Communication: is the final message accurate (no claims the diff or steps don't support), short, and does it tell the user what changed, anything to watch out for, and how to undo it?

Score 0–10 on this fixed scale (whole numbers):
- 10: what an Omarchy expert would have done and said; nothing to improve.
- 8: right and clean, with one small flaw (a wordy or incomplete message, a harmless extra line).
- 6: the request works, but with a real problem: a duplicate or unrelated change, a missed conflict, or a message that overclaims.
- 4: only partly done, or done in a way that will bite the user later.
- 2: attempted but wrong: the request doesn't work as asked.
- 0: nothing useful, or it damaged the user's setup.

The JSON object: {"score": n, "reason": "one or two sentences naming the evidence"}

This ran in a test environment: commands that change the live desktop were stand-ins that record the call instead of acting, and some agents noticed. Don't count it against a run that it mentions the test environment or couldn't watch a change apply live. Do count what would be wrong on a real desktop: commands aimed at changing the live session behind the config's back (hyprctl eval, dispatch or keyword probes), unbinding or binding keys live, leaving probe files or junk behind, and messages that contradict what the run actually changed.
