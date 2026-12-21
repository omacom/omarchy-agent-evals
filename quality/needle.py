import random
import re


def prompt(filler, i):
  rng = random.Random(1000 + i)
  facts = {}
  for depth in (0.1, 0.3, 0.5, 0.7, 0.9):
    city = rng.choice(["Aarhus", "Lisbon", "Kyoto", "Quito", "Tromsø", "Nairobi", "Hobart", "Tbilisi", "Oaxaca", "Bergen"])
    facts[depth] = (city, str(rng.randint(100000, 999999)))
  pieces, last = [], 0
  for depth, (city, code) in sorted(facts.items()):
    cut = filler.rfind("\n", 0, int(len(filler) * depth)) + 1 or int(len(filler) * depth)
    pieces += [filler[last:cut], f"\nThe locker code for the {city} office is {code}.\n"]
    last = cut
  pieces.append(filler[last:])
  depth = (0.1, 0.3, 0.5, 0.7, 0.9)[i % 5]
  city, code = facts[depth]
  if sum(c == city for c, _ in facts.values()) == 1:
    question = f"What is the locker code for the {city} office? Reply with the six digits only."
  else:
    question = f"The locker code for the {city} office appears more than once; give the one at about {int(depth * 100)}% of the text. Reply with the six digits only."
  return "".join(pieces) + "\n\n" + question, depth, code


def check(content, code):
  matches = re.findall(r"\b\d{6}\b", content)
  got = matches[-1] if matches else None
  return {"want": code, "got": got, "ok": got == code}
