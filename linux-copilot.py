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

VERSION = "0.2.0"
MODEL_DIR = os.environ.get(
    "NLC_MODEL", os.path.join(os.path.dirname(os.path.realpath(__file__)), "model")
)
# The 1.5B model was trained with exactly this system prompt (see its model card).
SYSTEM_PROMPT = "Translate the user's request into one Linux shell command. Output only the command."
# Weights ship as fp16; bf16 is well supported on CPU and keeps RAM at ~3 GB (fp32 would be ~6 GB).
DTYPE = "bfloat16"

# Patterns that deserve an extra warning before running.
# "/" on its own, or a top-level system directory.
SYS_PATHS = r"/((etc|boot|usr|bin|sbin|lib|lib64|var|root|dev|proc|sys)\b|(\s|$))"
DANGEROUS = [
    # Recursive delete / ownership / permission changes, flag in any position.
    r"\brm\b.*\s(-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)\b",
    r"\b(chmod|chown|chgrp)\b.*\s(-[a-zA-Z]*R[a-zA-Z]*|--recursive)\b",
    r"\bfind\b.*\s(-delete\b|-exec\s+(sudo\s+)?rm\b)",
    # Disk-level tools and raw device writes.
    r"\bdd\b", r"\bmkfs", r"\bshred\b", r"\bwipefs\b", r"\bfdisk\b", r"\bparted\b",
    r">\s*/dev/(sd|hd|vd|xvd|nvme|mmcblk)",
    # Overwriting or moving system paths.
    r"(^|[^>&0-9])>\s*" + SYS_PATHS,
    r"\bmv\b.*\s" + SYS_PATHS,
    # Stopping the system.
    r"\b(shutdown|reboot|poweroff|halt)\b", r"\binit\s+[06]\b", r"\bkill\s+-9\s+1\b",
    r":\(\)\s*\{",  # fork bomb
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
    model = AutoModelForCausalLM.from_pretrained(MODEL_DIR, dtype=DTYPE).eval()
    msgs = [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": intent}]
    enc = tok.apply_chat_template(
        msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True
    )
    out = model.generate(
        **enc, max_new_tokens=64, do_sample=False,
        pad_token_id=tok.pad_token_id or tok.eos_token_id,
    )
    text = tok.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return clean(text)


def clean(text):
    """Keep the first real command line, dropping any ``` fences or a leading '$ '."""
    for line in text.strip().splitlines():
        line = line.strip()
        if not line or line.startswith("```"):
            continue
        return line[2:].strip() if line.startswith("$ ") else line
    return ""


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        usage(0 if args else 1)
    if args[0] in ("-v", "--version"):
        print(f"linux-copilot {VERSION} - developed by Omniscry (omniscry.com)")
        return
    # Accept -x/--run anywhere, e.g. "linux-copilot restart nginx -x".
    run = any(a in ("-x", "--run") for a in args)
    args = [a for a in args if a not in ("-x", "--run")]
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
