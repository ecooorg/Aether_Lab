"""Long lives on a machine outside the Lab (a Kaggle notebook without secrets): does an agent get worse after its week?

Run as a plain script. It takes the public Lab, lives four islands at a time and leaves `lives-*.json` beside itself,
so that a stopped session keeps what was finished. Judges nothing; the islands are worn development ones.
"""

import os
import subprocess
import sys

REPO = "https://github.com/ecooorg/Aether_Lab.git"
PLAN = ["--learners", "ideas.hard+hunger,ideas.hunger+inquest", "--lives", "learner.none,unkept.none",
        "--days", "28", "--cases"]
SEEDS = ("49-52", "53-56", "57-60", "61-64")


def main() -> None:
    out, clone = os.getcwd(), "/tmp/lab"
    subprocess.run(["git", "clone", "--depth", "1", REPO, clone], check=True)
    subprocess.run(["git", "-C", clone, "log", "-1", "--format=commit %H"], check=True)
    for seeds in SEEDS:
        subprocess.run([sys.executable, "-m", "island.trial", *PLAN, "--seeds", seeds, "--out",
                        f"{out}/lives-{seeds}.json"], cwd=clone, check=True)
        print("finished", seeds, flush=True)


if __name__ == "__main__":
    main()
