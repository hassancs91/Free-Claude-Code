"""Give a task to the free model and check the result.

    python run.py                          list the tasks
    python run.py t4-mini-app              run one task on the model your Claude Code is set to
    python run.py t4-mini-app --model some/new-model:free
    python run.py t4-mini-app --settings ../settings/local/settings.json
    python run.py t5-five-sessions         one app over five sessions, a new conversation each time

Each run gets its own new folder in runs/. The score is what a script measured, not what the model said.

It stops when your Claude Code is not set to a free model, so it never uses a paid plan by mistake.
The model may write files in the run's folder and start only "python -m unittest". Tasks t1 and t2
start the Python code the model wrote, on your computer: use a virtual machine or Docker if you
don't want that.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL_NAMES = (
    "ANTHROPIC_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "CLAUDE_CODE_SUBAGENT_MODEL",
)
TOOLS = "Read,Glob,Grep,Bash(python -m unittest:*),Bash(python3 -m unittest:*)"
LOCAL = re.compile(r"https?://(127\.0\.0\.1|localhost|\[::1\])(:\d+)?/?$")


def stop(message: str) -> None:
    sys.exit(f"Stopped: {message}")


def read_settings(path: Path) -> dict:
    try:
        found = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        stop(f"{path} is not a file with valid JSON. A missing comma or quote is the usual reason.")
    return found if isinstance(found, dict) else {}


def check_free(env: dict) -> None:
    """Stops when this run could cost money: no other address, or a model that is not free."""
    address, model = str(env.get("ANTHROPIC_BASE_URL", "")), str(env.get("ANTHROPIC_MODEL", ""))
    if not address or "anthropic.com" in address:
        stop("your Claude Code is not set to a free model, so this would use your paid plan. Follow the README first.")
    if not model:
        stop("the settings name no model (ANTHROPIC_MODEL).")
    for name in MODEL_NAMES:
        value = str(env.get(name, ""))
        if not value:
            stop(f"{name} is missing in the settings, so a part of the work could go to a paid model.")
        # An OpenRouter name has a slash; a local name such as qwen3.5:9b has none.
        if not value.endswith(":free") and ("/" in value or not LOCAL.match(address)):
            stop(f"'{value}' is not a free model: on OpenRouter a free model's name ends in :free.")
    if "PASTE-YOUR-KEY" in str(env.get("ANTHROPIC_AUTH_TOKEN", "")):
        stop("your key is not in the settings file yet.")


def tasks() -> list[str]:
    return sorted(p.name for p in HERE.iterdir() if re.match(r"t\d", p.name) and p.is_dir())


def new_folder(task: str, model: str) -> Path:
    name = f"{task}-{re.sub(r'[^a-z0-9.]+', '-', model.lower()).strip('-')}"
    number = 1
    while (HERE / "runs" / f"{name}-{number}").exists():
        number += 1
    return HERE / "runs" / f"{name}-{number}"


def ask_claude(claude: str, prompt: str, work: Path, extra: Path | None, minutes: int) -> str:
    """Runs Claude Code once in the work folder. Returns its last words, or what went wrong."""
    command = [claude, "-p", "--permission-mode", "acceptEdits", "--max-turns", "60"]
    command += ["--allowedTools", TOOLS]
    if extra:
        command += ["--settings", str(extra)]
    try:
        done = subprocess.run(
            command,
            cwd=work,
            input=prompt,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=minutes * 60,
        )
    except subprocess.TimeoutExpired:
        return f"(stopped after {minutes} minutes; the files so far are checked)"
    return (done.stdout.strip() or done.stderr.strip() or "(no answer)")[-600:]


def check(task: Path, work: Path, shots: Path, session: int | None) -> str:
    """The check's own last lines: the names that failed, then passed/total."""
    if (task / "check.py").is_file():
        command, folder = [sys.executable, str(task / "check.py")], work
    else:
        node = shutil.which("node")
        if not node or not (HERE / "node_modules" / "playwright").is_dir():
            return 'not checked: run "npm install" and "npx playwright install chromium" in test-tasks once'
        command, folder = [node, str(task / "check.mjs"), str(work), str(shots)], HERE
        command += [str(session)] if session else []
    try:
        done = subprocess.run(
            command,
            cwd=folder,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=240,
        )
    except subprocess.TimeoutExpired:
        return "the check did not finish"
    lines = done.stdout.strip().splitlines()
    if not lines or not re.fullmatch(r"\d+/\d+", lines[-1]):
        if "playwright install" in done.stderr:
            return 'not checked: run "npx playwright install chromium" in test-tasks once'
        return "the check could not run: " + (done.stderr.strip().splitlines() or ["no reason given"])[-1]
    return "\n".join(lines[-2:])


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Give a task to the free model and check the result.")
    parser.add_argument("task", nargs="?", help="the task's folder name")
    parser.add_argument("--model", help="another model for this run only")
    parser.add_argument("--settings", type=Path, help="a settings file for this run only")
    parser.add_argument("--minutes", type=int, default=30, help="the most time per conversation")
    args = parser.parse_args()
    if not args.task:
        print("The tasks:\n  " + "\n  ".join(tasks()) + "\nRun one with: python run.py <task>")
        return
    if args.task not in tasks():
        stop(f"there is no task named '{args.task}'. The tasks: {', '.join(tasks())}.")
    if not 1 <= args.minutes <= 600:
        stop("--minutes must be between 1 and 600.")
    if args.settings and not args.settings.is_file():
        stop(f"there is no file {args.settings}.")
    claude = shutil.which("claude")
    if not claude:
        stop("the command 'claude' is not found. Install Claude Code, then open a new terminal.")

    home = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    chosen = read_settings(args.settings) if args.settings else {}
    override = {name: args.model for name in MODEL_NAMES} if args.model else {}
    general = read_settings(home / "settings.json").get("env") or {}
    env = {**os.environ, **general, **(chosen.get("env") or {}), **override}
    check_free(env)

    task, model = HERE / args.task, env["ANTHROPIC_MODEL"]
    run = new_folder(args.task, model)
    work = run / "work"
    work.mkdir(parents=True)
    if (task / "seed").is_dir():
        shutil.copytree(task / "seed", work, dirs_exist_ok=True)
    prompts = [p.read_text(encoding="utf-8") for p in sorted(task.glob("session-*.txt"))]
    sessions = len(prompts)
    prompts = prompts or [(task / "prompt.txt").read_text(encoding="utf-8")]

    # The settings for this run, in a private file of the system's temporary folder, removed after it.
    extra = None
    if chosen or override:
        chosen["env"] = {**(chosen.get("env") or {}), **override}
        handle, name = tempfile.mkstemp(suffix=".json")
        extra = Path(name)
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            json.dump(chosen, file)
    print(f"{args.task} on {model}\nThe files: {work}", flush=True)
    report = [f"{args.task} on {model}"]
    try:
        for number, prompt in enumerate(prompts, 1):
            started = time.time()
            answer = ask_claude(claude, prompt, work, extra, args.minutes)
            seconds = round(time.time() - started)
            session = number if sessions else None
            score = check(task, work, run / "shots", session)
            title = f"Session {number}" if sessions else "Result"
            report.append(f"{title}, {seconds // 60} min {seconds % 60} s: {score}\nThe model said: {answer}")
            print(report[-1], flush=True)
            if "API Error" in answer:
                print("The model's server refused. See 'When something goes wrong' in the README.")
                break
    except KeyboardInterrupt:
        print("Stopped by you. The files so far are kept.")
    finally:
        if extra:
            extra.unlink(missing_ok=True)
        (run / "report.txt").write_text("\n\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
