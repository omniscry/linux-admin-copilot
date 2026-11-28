#!/usr/bin/env python3
"""linux-copilot - turn a plain-English intent into a Linux command.

Usage:
  linux-copilot show disk usage          print a suggested command
  linux-copilot -x restart nginx         suggest, then ask before running it
"""
import os
import re
import subprocess
import sys
import warnings

os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
warnings.filterwarnings("ignore")

VERSION = "0.1.0"
MODEL_DIR = os.environ.get(
    "NLC_MODEL", os.path.join(os.path.dirname(os.path.realpath(__file__)), "model")
)

# Patterns that deserve an extra warning before running.
DANGEROUS = [
    r"\brm\s+-[a-z]*r", r"\bdd\b", r"\bmkfs", r"\bshred\b", r"\bwipefs\b",
    r"\bchmod\s+-R", r"\bchown\s+-R", r">\s*/dev/sd", r":\(\)\s*\{",
    r"\bshutdown\b", r"\breboot\b", r"\bkill\s+-9\s+1\b", r"\bfdisk\b", r"\bparted\b",
]

RED, YELLOW, GREEN, BOLD, RESET = "\033[31m", "\033[33m", "\033[32m", "\033[1m", "\033[0m"
if not sys.stdout.isatty():
    RED = YELLOW = GREEN = BOLD = RESET = ""


def usage(code=0):
    print(__doc__.strip())
    sys.exit(code)


def suggest(intent):
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from transformers.utils import logging
    logging.disable_progress_bar()

    if not os.path.isdir(MODEL_DIR):
        sys.exit(f"Model not found at {MODEL_DIR}. Re-run install.sh.")

    tok = AutoTokenizer.from_pretrained(MODEL_DIR)
    model = AutoModelForCausalLM.from_pretrained(MODEL_DIR).eval()
    ids = tok(f"Intent: {intent}\nCommand:", return_tensors="pt")
    out = model.generate(
        **ids, max_new_tokens=64, do_sample=False,
        repetition_penalty=1.2, pad_token_id=tok.eos_token_id,
    )
    text = tok.decode(out[0][ids.input_ids.shape[1]:], skip_special_tokens=True)
    return text.split("\n")[0].strip()


def main():
    args = sys.argv[1:]
    run = False
    if not args or args[0] in ("-h", "--help"):
        usage(0 if args else 1)
    if args[0] in ("-v", "--version"):
        print(f"linux-copilot {VERSION} - developed by Omniscry (omniscry.com)")
        return
    if args[0] in ("-x", "--run"):
        run, args = True, args[1:]
        if not args:
            usage(1)

    cmd = suggest(" ".join(args))
    if not cmd:
        sys.exit("No command suggested. Try rephrasing.")

    if not run:
        print(cmd)
        return

    print(f"{BOLD}{GREEN}{cmd}{RESET}")
    if any(re.search(p, cmd) for p in DANGEROUS):
        print(f"{RED}{BOLD}Warning: this command can destroy data or stop the system.{RESET}")
    try:
        answer = input(f"{YELLOW}Run it? [y/N] {RESET}").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return
    if answer == "y":
        sys.exit(subprocess.call(cmd, shell=True))


if __name__ == "__main__":
    main()
