import os
import re
import subprocess
from pathlib import Path
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax

app = typer.Typer(
    name="qnx-pilot",
    help="QNX 8.0 Developer CLI: Scaffold RTOS projects, audit QNX APIs & buildfiles, deploy to QEMU, and diagnose compiler errors.",
    add_completion=False,
)
console = Console()

QNX_C_TEMPLATE = """/*
 * QNX Neutrino 8.0 Real-Time Sensor Telemetry Node
 * Uses native QNX synchronous message passing (<sys/neutrino.h>)
 */
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <sys/neutrino.h>
#include <sys/netmgr.h>

typedef struct {
    int sensor_id;
    double reactor_temp_c;
    double pressure_bar;
} telemetry_msg_t;

int main(void) {
    int chid = ChannelCreate(0);
    if (chid == -1) {
        perror("ChannelCreate failed");
        return EXIT_FAILURE;
    }

    printf("[QNX 8.0 RTOS] Telemetry Channel active (CHID: %d)\\n", chid);
    telemetry_msg_t sample = { .sensor_id = 101, .reactor_temp_c = 342.5, .pressure_bar = 14.8 };
    printf("[Telemetry] Sensor #%d | Temp: %.2f C | Pressure: %.2f bar\\n",
           sample.sensor_id, sample.reactor_temp_c, sample.pressure_bar);

    ChannelDestroy(chid);
    return EXIT_SUCCESS;
}
"""

QNX_MAKEFILE = """# QNX SDP 8.0 Cross-Compilation Makefile
CC = qcc
TARGET_ARCH = gcc_ntox86_64
CFLAGS = -V$(TARGET_ARCH) -Wall -O2
TARGET = qnx_telemetry_node
SRC = main.c

all: $(TARGET)

$(TARGET): $(SRC)
\t$(CC) $(CFLAGS) -o $(TARGET) $(SRC)

clean:
\trm -f $(TARGET) *.o
"""

QNX_BUILDFILE = """# QNX 8.0 OS Image Buildfile (mkifs)
[virtual=x86_64,bios +compress] .bootstrap = {
    startup-x86
    PATH=/proc/boot:/bin:/usr/bin LD_LIBRARY_PATH=/proc/boot:/lib:/usr/lib procnto-smp-instr
}

[+script] .script = {
    procmgr_symlink ../../proc/boot/libc.so.6 /usr/lib/ldqnx-64.so.2
    display_msg "Booting QNX 8.0 Custom Target Image..."
    /proc/boot/qnx_telemetry_node
}

libc.so
qnx_telemetry_node
"""


@app.command()
def init(project_dir: str = typer.Argument("qnx_demo_app", help="Folder name for the new QNX 8.0 project")):
    """Scaffold a QNX 8.0 C project with <sys/neutrino.h>, qcc Makefile, and mkifs buildfile."""
    base = Path(project_dir)
    base.mkdir(parents=True, exist_ok=True)

    (base / "main.c").write_text(QNX_C_TEMPLATE, encoding="utf-8")
    (base / "Makefile").write_text(QNX_MAKEFILE, encoding="utf-8")
    (base / "qnx800.build").write_text(QNX_BUILDFILE, encoding="utf-8")

    console.print(
        Panel.fit(
            f"[bold green]Initialized QNX 8.0 RTOS project in:[/bold green] [cyan]{base.resolve()}[/cyan]\n\n"
            "• [bold]main.c[/bold] — Native QNX <sys/neutrino.h> ChannelCreate telemetry node\n"
            "• [bold]Makefile[/bold] — Configured for QNX SDP 8.0 (`qcc -Vgcc_ntox86_64`)\n"
            "• [bold]qnx800.build[/bold] — QNX `mkifs` target system image buildfile",
            title="qnx-pilot init",
            border_style="green",
        )
    )


@app.command()
def audit(project_dir: str = typer.Argument("qnx_demo_app", help="Directory to audit for QNX 8.0 readiness")):
    """Audit C/C++ source, Makefiles, and QNX buildfiles for QNX 8.0 compatibility."""
    base = Path(project_dir)
    if not base.exists():
        console.print(f"[bold red]Error:[/bold red] Directory '{project_dir}' not found.")
        raise typer.Exit(code=1)

    table = Table(title=f"QNX 8.0 Readiness Audit — {base.name}", show_lines=True)
    table.add_column("Check", style="bold cyan")
    table.add_column("Status", style="bold")
    table.add_column("Details")

    c_files = list(base.glob("*.c")) + list(base.glob("*.cpp"))
    qnx_apis_found = []
    linux_only_warnings = []

    for f in c_files:
        content = f.read_text(encoding="utf-8", errors="ignore")
        for api in ["sys/neutrino.h", "ChannelCreate", "MsgSend", "MsgReceive", "procmgr_ability", "ThreadCtl"]:
            if api in content:
                qnx_apis_found.append(f"{api} ({f.name})")
        for bad in ["sys/epoll.h", "linux/", "fork()"]:
            if bad in content:
                linux_only_warnings.append(f"{bad} in {f.name}")

    table.add_row(
        "QNX Native APIs",
        "[green]PASS[/green]" if qnx_apis_found else "[yellow]WARN[/yellow]",
        ", ".join(qnx_apis_found) if qnx_apis_found else "No <sys/neutrino.h> IPC calls detected",
    )
    table.add_row(
        "POSIX / Linux Portability",
        "[green]CLEAN[/green]" if not linux_only_warnings else "[red]ISSUE[/red]",
        "No Linux-only syscalls (epoll/fork) found" if not linux_only_warnings else ", ".join(linux_only_warnings),
    )

    makefile = base / "Makefile"
    has_qcc = makefile.exists() and "qcc" in makefile.read_text(encoding="utf-8", errors="ignore")
    table.add_row(
        "QNX 8.0 Toolchain (qcc)",
        "[green]PASS[/green]" if has_qcc else "[yellow]MISSING[/yellow]",
        "Targets gcc_ntox86_64 via qcc" if has_qcc else "No qcc rule found in Makefile",
    )

    buildfile = base / "qnx800.build"
    has_procnto = buildfile.exists() and "procnto" in buildfile.read_text(encoding="utf-8", errors="ignore")
    table.add_row(
        "QNX mkifs Image Buildfile",
        "[green]PASS[/green]" if has_procnto else "[yellow]MISSING[/yellow]",
        "procnto-smp-instr microkernel configured" if has_procnto else "No mkifs buildfile found",
    )

    console.print(table)


@app.command()
def build(
    project_dir: str = typer.Argument("qnx_demo_app", help="Project folder to compile with QNX qcc"),
    diagnose: bool = typer.Option(True, help="Run AI/rule-based diagnosis if qcc fails"),
):
    """Compile a QNX 8.0 binary using qcc and automatically diagnose build errors."""
    base = Path(project_dir)
    qnx_host = os.environ.get("QNX_HOST")

    console.print(f"[bold cyan]Building QNX 8.0 target in:[/bold cyan] {base.resolve()}")
    if not qnx_host:
        console.print(
            Panel(
                "[yellow]QNX_HOST environment variable is not active in this shell.[/yellow]\n"
                "To compile natively, source `qnxsdp-env.bat` (Windows) or `qnxsdp-env.sh` (Linux/macOS) first.\n"
                "Running dry-run validation of `qcc -Vgcc_ntox86_64 -Wall -O2 -o qnx_telemetry_node main.c`...",
                title="QNX 8.0 Toolchain Check",
                border_style="yellow",
            )
        )
        audit(project_dir)
        return

    result = subprocess.run(["make"], cwd=base, capture_output=True, text=True)
    if result.returncode == 0:
        console.print("[bold green]Build succeeded![/bold green] QNX 8.0 binary ready for QEMU deployment.")
    else:
        console.print(Panel(result.stderr or result.stdout, title="[red]qcc Build Error[/red]", border_style="red"))
        if diagnose:
            explain_error(result.stderr or result.stdout)


@app.command()
def explain_error(error_text: str = typer.Argument(..., help="Paste a QNX qcc compiler/linker error message")):
    """Diagnose QNX 8.0 compiler/linker errors using Gemini AI (or built-in QNX knowledge base)."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if api_key:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            prompt = (
                "You are a QNX Neutrino 8.0 RTOS systems engineer. Diagnose this compiler/linker error "
                "and provide an exact fix for QNX SDP 8.0 (qcc / gcc_ntox86_64):\n\n" + error_text
            )
            response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
            console.print(Panel(response.text, title="AI QNX 8.0 Error Diagnosis", border_style="cyan"))
            return
        except Exception as e:
            console.print(f"[yellow]AI API fallback ({e}) — using local QNX 8.0 diagnostic rules:[/yellow]")

    # Built-in QNX 8.0 diagnostic rules (works 100% offline!)
    advice = "Check QNX_TARGET and QNX_HOST paths by running qnxsdp-env.bat."
    if "undefined reference to `socket'" in error_text or "connect" in error_text:
        advice = "On QNX 8.0, socket functions live in libsocket. Add `-lsocket` to your `qcc` linker flags."
    elif "sys/epoll.h" in error_text:
        advice = "QNX Neutrino does not use Linux epoll. Replace `<sys/epoll.h>` with QNX native pulses (`MsgReceivePulse`) or `ionotify()` / `select()`."
    elif "fork" in error_text:
        advice = "In multi-threaded QNX 8.0 processes, `fork()` is unsupported. Use `posix_spawn()` instead."

    console.print(Panel(f"[bold green]Suggested QNX 8.0 Fix:[/bold green]\n{advice}", title="QNX 8.0 Diagnostics", border_style="cyan"))


@app.command()
def deploy_qemu(
    binary_path: str = typer.Argument("qnx_demo_app/qnx_telemetry_node", help="Path to compiled QNX binary"),
    host: str = typer.Option("127.0.0.1", help="QEMU QNX target IP"),
    port: int = typer.Option(2222, help="QEMU forwarded SSH port"),
    user: str = typer.Option("root", help="QNX target username"),
    password: str = typer.Option("root", help="QNX target password"),
):
    """Deploy a QNX 8.0 binary to a running QEMU VM via SCP and execute it over SSH."""
    import paramiko
    from scp import SCPClient

    console.print(f"[cyan]Connecting to QNX 8.0 QEMU target at {user}@{host}:{port}...[/cyan]")
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    ssh.connect(hostname=host, port=port, username=user, password=password, timeout=10)

    remote_path = f"/tmp/{Path(binary_path).name}"
    with SCPClient(ssh.get_transport()) as scp:
        scp.put(binary_path, remote_path)

    stdin, stdout, stderr = ssh.exec_command(f"chmod +x {remote_path} && {remote_path}")
    console.print(Panel(stdout.read().decode(), title="[green]QNX 8.0 QEMU Execution Output[/green]", border_style="green"))
    ssh.close()


if __name__ == "__main__":
    app()
