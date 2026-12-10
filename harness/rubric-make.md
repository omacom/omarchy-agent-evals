The run folder answers a request (request.txt), made through Omarchy's own make flow. It has:
- checklist.md: the spec. Items marked AUTOMATIC were measured already; take them as facts. Score every item marked JUDGE.
- pre/: the first delivery: shots/ (screenshots; play-sheet.jpg, idle-sheet.jpg and reload-sheet.jpg are contact sheets of scripted play sessions in time order; app shots are named after the keys pressed), made/ (the files made: read the key ones), metrics.json, final-message.txt.
- final/: the same after the user's feedback (feedback.txt). Judge the feedback items by comparing final/ with pre/.
- desktop-steps.log: the desktop commands the agent ran (theme set, bar put, launch).

Look at every screenshot and read the code behind each JUDGE item; don't trust a final message's claims over the screenshots and files. Judge as a demanding user with good taste who wants to keep using the thing.

Score each JUDGE item:
- 1: fully met; a demanding user would have nothing to add.
- 0.5: partly met, or met with a flaw a user would notice.
- 0: not met, or it can't be seen to be met from the evidence.
Give a reason of one short sentence naming the evidence (a file, a screenshot, a line).

The JSON object:
{"spec": {"<item id>": [score, "reason"], ...}, "feedback": {"<item id>": [score, "reason"], ...}, "best": "the best thing about it", "worst": "the biggest problem"}
Include only the JUDGE items in "spec" and "feedback".

This ran in a test environment: commands that change the live desktop (theme set, bar put, launch) were stand-ins that record the call, and some agents noticed. Don't count that against a run; desktop-steps.log shows what it ran.
