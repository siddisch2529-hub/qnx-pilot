# qnx-pilot

\# qnx-pilot — QNX 8.0 Developer CLI \& RTOS Readiness Auditor



\*\*Category:\*\* Developer Tooling \& Host Tools (Category 4) + Best Codelab / Tutorial Bonus  

\*\*QNX Version:\*\* QNX Software Development Platform (SDP) 8.0 (`QNX Neutrino 8.0`)  

\*\*Target Environment:\*\* Host CLI (Windows / Linux / macOS) targeting QNX 8.0 (`x86\_64` / QEMU)  

\*\*Toolchain:\*\* QNX SDP 8.0 (`qcc -Vgcc\_ntox86\_64`, `mkifs`) \& Python 3.12+



\## Overview

`qnx-pilot` is an open-source host-based developer CLI that accelerates onboarding and development for \*\*QNX Neutrino 8.0\*\*. It scaffolds native QNX RTOS projects, statically audits C/C++ codebases and `mkifs` buildfiles for QNX 8.0 compatibility, automates QEMU binary deployment over SSH/SCP, and provides AI-assisted QNX compiler/linker diagnostics.



\## Proof of QNX 8.0 Integration

\- \*\*Native QNX Microkernel APIs:\*\* Scaffolds and validates `<sys/neutrino.h>` synchronous message passing (`ChannelCreate`, `MsgSend`, `MsgReceive`, `ChannelDestroy`) rather than Linux-only syscalls (`epoll`, `fork`).

\- \*\*QNX 8.0 Toolchain \& Image Generation:\*\* Generates pre-configured `Makefiles` invoking `qcc -Vgcc\_ntox86\_64` and QNX `mkifs` target system buildfiles referencing `procnto-smp-instr` and `ldqnx-64.so.2`.

\- \*\*QNX-Specific Error Diagnostics:\*\* Detects QNX linker/portability issues (such as `-lsocket`, `posix\_spawn()`, and pulse-based IPC replacements) via Gemini AI or built-in offline QNX rules.



\## Installation \& Quickstart



\### 1. Clone and Install Dependencies

```bash

git clone https://github.com

cd qnx-pilot

python -m venv venv

\# Windows:

venv\\Scripts\\activate

\# Linux/macOS:

\# source venv/bin/activate



python -m pip install -r requirements.txt

```



\### 2. Run Commands

```bash

\# 1. Scaffold a new QNX 8.0 RTOS telemetry project

python qnx\_pilot.py init my\_reactor\_node



\# 2. Audit source code, Makefile, and mkifs buildfile for QNX 8.0 readiness

python qnx\_pilot.py audit my\_reactor\_node



\# 3. Diagnose a QNX qcc compiler/linker error

python qnx\_pilot.py explain-error "undefined reference to socket"



\# 4. Build with QNX SDP 8.0 (requires qnxsdp-env sourced)

python qnx\_pilot.py build my\_reactor\_node



\# 5. Deploy compiled binary to a running QNX 8.0 QEMU VM

python qnx\_pilot.py deploy-qemu my\_reactor\_node/qnx\_telemetry\_node --port 2222

```



\## Codelab / Tutorial

See \[CODELAB.md](./CODELAB.md) for a step-by-step beginner guide on setting up QNX SDP 8.0, scaffolding your first real-time message-passing application, and automating builds with `qnx-pilot`.



\## License

MIT License — see \[LICENSE](./LICENSE).



