# free-claude-code

Two ways to use [Claude Code](https://code.claude.com/docs/en/overview) for free, with the exact files from the video.

| | Way 1: OpenRouter | Way 2: your own PC |
|---|---|---|
| Cost | $0 | $0, with your own hardware |
| Limit | 50 requests a day (1,000 after you buy $10 of credits one time) | No daily limit |
| You need | A free account | A good graphics card (tested on 12 GB) |
| Your code | Goes to OpenRouter and the model's provider | Stays on your computer |
| Setup | One settings file | Ollama, one settings file and the relay |

If you are starting, use way 1.

These are free models, **not Claude**. They can build small tools, animations and a first app, but they make more mistakes than Claude, so always check the result.

| Folder | What it is |
|---|---|
| [settings/](settings) | The two settings files: `cloud` for way 1, `local` for way 2 |
| [relay/](relay) | A small program that fixes plan mode on OpenRouter, and is needed for way 2 |
| [search-tool/](search-tool) | Web search for free models, no key |
| [test-tasks/](test-tasks) | The tasks from the video, with the scripts that check them, to test any new free model |

Download everything with the green **Code** button, then **Download ZIP**.

## Before you start

1. **Install Claude Code.** On Windows, in PowerShell: `irm https://claude.ai/install.ps1 | iex`. On Mac or Linux: `curl -fsSL https://claude.ai/install.sh | bash`. Then open a new terminal.
2. **[Python](https://www.python.org/downloads/) 3.9 or newer**, for the relay, the search tool and the tests. Way 1 works without it. On Mac and Linux, write `python3` where this page says `python`.

> **Already use Claude Code with a paid plan?** Don't put these files in your user folder: every project would switch to the free model. Use [one project folder](#use-it-in-one-project-only) instead.

## Way 1: OpenRouter

1. Create a free account on [openrouter.ai](https://openrouter.ai).
2. Open [Keys](https://openrouter.ai/settings/keys), create a key and copy it. Keep it private, like a password.
3. Copy [settings/cloud/settings.json](settings/cloud/settings.json) to this place. If the `.claude` folder is not there, create it.
   - Windows: `C:\Users\YOUR-NAME\.claude\settings.json`
   - Mac and Linux: `~/.claude/settings.json`
4. In the file, put your key in place of `PASTE-YOUR-KEY-HERE`, and save.
5. Open a terminal in your project's folder and type `claude`. It doesn't ask you to sign in, and the model's name at the top is `nvidia/nemotron-3.5-super-vl:free`.

If you already have a `settings.json` there, don't replace it: add the `env` and `permissions` parts to it.

**Keep the `permissions` part.** Without it, Claude Code can start in auto mode, and OpenRouter answers "Insufficient credits". With it, Claude Code edits files without asking, and still asks before most commands.

**Privacy:** the provider of a free model can keep what you send and use it. NVIDIA logs what goes to the free Nemotron model to improve its products. Don't send private code or client data this way.

### Use it in one project only

Put the same file in your project instead: `your-project/.claude/settings.json`. Only this project uses the free model, and the rest of your computer stays as it was.

- On a new install, start it the first time with `claude --settings .claude/settings.json`, or it asks you to sign in. After that, `claude` is enough.
- Your key is now inside the project. Add `.claude/settings.json` to the project's `.gitignore`, so you never publish it.

### Plan mode

On OpenRouter, plan mode and auto mode fail with "Insufficient credits", even on a free model. The reason is one extra field that Claude Code adds to the request. The relay removes it:

1. In a second terminal, in this project's folder: `python relay/relay.py`. Leave it open.
2. In your settings file, change one line: `"ANTHROPIC_BASE_URL": "http://127.0.0.1:9000"`.
3. Start Claude Code again.

To go back, put `https://openrouter.ai/api` in that line again.

## Way 2: your own PC

1. Install [Ollama](https://ollama.com/download).
2. Give it more memory for the conversation. In the Ollama app, open **Settings** and set **Context length** to **64k**. With less than 24 GB of graphics memory it starts with 4k, and Claude Code's own instructions are already three times bigger. (Without the app: start it with `OLLAMA_CONTEXT_LENGTH=65536 ollama serve`.)
3. Download the model, 6.6 GB: `ollama pull qwen3.5:9b`
4. Copy [settings/local/settings.json](settings/local/settings.json) to `.claude/settings.json`, in your user folder or in one project, as in way 1. There is no key to paste.
5. In a second terminal, in this project's folder: `python relay/relay.py ollama`. Leave it open.
6. Open a terminal in your project's folder and type `claude`. The first answer takes longer, because the model is loading.

What the four fixes are:

| Fix | Where | Why |
|---|---|---|
| A bigger memory for the conversation | Ollama's 64k, and `CLAUDE_CODE_MAX_CONTEXT_TOKENS` | Claude Code's instructions don't fit in 4k |
| Less memory kept free for the answer | `CLAUDE_CODE_MAX_OUTPUT_TOKENS` | Claude Code keeps 32k free, half of the 64k |
| One feature off | `ENABLE_TOOL_SEARCH` | The local server refuses it. Off, MCP tools and web fetch work |
| The relay | `ANTHROPIC_BASE_URL` | Qwen 3.5 refuses a system message in the middle of the conversation |

To use another model from Ollama, change its name in the five lines that hold `qwen3.5:9b`.

**What was tested:** I ran this setup with Qwen 3.5 9B in Ollama, from a model file I added myself, in December 2026. After that I tidied up the relay and added the `permissions` part to the settings file, and I did not run these last versions with Ollama again. If something fails, open an issue.

**The bigger model in the video** is Qwen4 35B (A3B). I ran it with [llama.cpp](https://github.com/ggml-org/llama.cpp), not with Ollama, on a 12 GB card and 12 GB of RAM. In Ollama it is `qwen4:35b-a3b`, a 37 GB download that I did not test.

## Web search

Claude Code's own web search doesn't work with these models. This small tool replaces it.

1. Add it once, with the full path of the file on your computer:

   ```
   claude mcp add --scope user search -- python "C:/PATH-TO/free-claude-code/search-tool/search_mcp.py"
   ```

2. In your settings file, change the `permissions` part to this. It turns off the search that doesn't work, and lets the new one run without asking. Without it, the model often picks the wrong one:

   ```json
   "permissions": {
     "defaultMode": "acceptEdits",
     "allow": ["mcp__search"],
     "deny": ["WebSearch"]
   }
   ```

3. Start Claude Code again and ask: *search the web for ...*

It reads DuckDuckGo's result page. DuckDuckGo often refuses automatic searches, sometimes after only a few, and the tool then says so. Use it for a search now and then, not for heavy research.

## Pictures

Nemotron can't read pictures through this setup. In my tests one free cloud model could: `particle-ai/particle-1:free`. On my PC, Qwen 3.5 9B could too, tested with llama.cpp and not with Ollama.

## Test a new free model

The tasks and checks from the video are in [test-tasks/](test-tasks). See [test-tasks/README.md](test-tasks/README.md).

```
cd test-tasks
python run.py t4-mini-app --model maker/new-model:free
```

## When something goes wrong

| You see | Do this |
|---|---|
| `claude` is not recognized | Close the terminal and open a new one. Then see [the install help](https://code.claude.com/docs/en/troubleshoot-install) |
| It asks you to sign in | It doesn't read your file. Check its place and its name (Windows can hide a second ending: `settings.json.txt`). In a project folder, start once with `--settings .claude/settings.json` |
| `402 Insufficient credits` | You are in plan mode or auto mode. Press Shift+Tab until you see "accept edits", or use the [relay](#plan-mode) |
| "doesn't recognize the model", and a context window of 1m tokens | Only a note. For the free Nemotron model 1m is the right size |
| `429`, or it waits for a long time | The model is busy, or you used the 50 requests of today. Wait, or try another free model |
| An error about data policy or privacy | OpenRouter needs your permission to use free models that train on what you send. It is the model training setting in [privacy settings](https://openrouter.ai/settings/privacy) |
| `System message must be at the beginning` | The relay is not in use: check that it is open and that the address in the settings is `http://127.0.0.1:9000` |
| It can't connect to `127.0.0.1:9000` | The relay is closed. Start it again |
| On your PC it forgets the task or stops early | Type `ollama ps` while it works: CONTEXT must be 65536 |

Free models and their limits change. Way 1 was tested on 30 December 2026. Check [OpenRouter's limits](https://openrouter.ai/docs/api/reference/limits) and [the free models of today](https://openrouter.ai/models?max_price=0).

## Go back to normal

Delete the `env` part of the settings file, or the whole file if it holds nothing else. To remove the search tool: `claude mcp remove --scope user search`, and take `WebSearch` out of `deny`.

---

Made by [Hasan Aboul Hasan](https://learnwithhasan.com). Not connected with Anthropic, OpenRouter, Ollama or NVIDIA. [MIT License](LICENSE).
