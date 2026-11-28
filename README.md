# linux-admin-copilot

Type what you want to do. Get the Linux command.

**Developed by [Omniscry](https://omniscry.com)**

```
$ linux-copilot restart nginx
sudo systemctl restart nginx

$ linux-copilot check memory
free -m
```

Runs **fully offline on your CPU** with a small fine-tuned model
([omniscry/linux-admin-copilot-0.5b](https://huggingface.co/omniscry/linux-admin-copilot-0.5b)).
No API keys, nothing leaves your machine.

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/omniscry/linux-admin-copilot/main/install.sh | bash
```

Or from a clone:

```bash
git clone https://github.com/omniscry/linux-admin-copilot.git
cd linux-admin-copilot
bash install.sh
```

Needs Linux, Python 3.9+, and about 3 GB of disk (Python packages + model).

## Usage

```bash
linux-copilot show disk usage        # print the suggested command
linux-copilot -x add user john       # show it, warn if dangerous, ask before running
linux-copilot --version
```

## ⚠️ Safety

The model **suggests** commands and can be wrong. Always read a command before running it.
`linux-copilot` never runs anything unless you use `-x` and answer `y`, and it warns about
destructive patterns like `rm -r`, `dd`, `mkfs` and `chmod -R`.
Don't pipe `linux-copilot` output into a shell.

## Uninstall

```bash
bash uninstall.sh
```

## How it works

[Qwen2.5-Coder-0.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B) fine-tuned on about
27K intent → command pairs from NL2Bash, NLC2CMD, mecha-org/linux-command-dataset and
tldr-pages. See the [model card](https://huggingface.co/omniscry/linux-admin-copilot-0.5b)
for training details, data licenses and known limitations.

## Contributing

Bad suggestion? Open an issue with the intent, what `linux-copilot` gave you, and the command you
expected. These become training data for the next version.

## License

Apache 2.0. Model and dataset licenses are listed on the model card.

## About

linux-copilot is developed and maintained by **Omniscry** — [omniscry.com](https://omniscry.com).
