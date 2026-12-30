# Test tasks

The jobs from the video. Each one has a prompt and a script that checks the result, so the score is measured, not guessed.

| Task | What the model must build | Checks |
|---|---|---|
| `t1-small-program` | A Python program with its own tests | 8 |
| `t2-fix-bugs` | A small shop project with four bugs to fix | 8 |
| `t3-code-picture` | An animated night scene | 7 |
| `t4-mini-app` | An expense tracker | 11 |
| `t5-five-sessions` | One task board over five sessions, each adds features | 30 at the end |
| `t7-motion-chart`, `t7-motion-flow`, `t7-motion-title` | Motion graphics of 10 seconds | 7 each |
| `t9-scene-launch`, `t9-scene-tree`, `t9-scene-sea` | A rocket launch, a growing tree, an underwater world | 7 each |

The checks of the animations only see that the picture is there, has the right size and moves. Open the file and look at it yourself: a full score can still look bad.

## Run them

Set up Claude Code with a free model first ([README](../README.md)). You need Python, and for every task except t1 and t2 also [Node.js](https://nodejs.org) 18 or newer and a test browser, installed once:

```
cd test-tasks
npm install
npx playwright install chromium
```

Then:

```
python run.py                                              the list of tasks
python run.py t4-mini-app                                  with the model you use now
python run.py t4-mini-app --model maker/new-model:free     with another free model
python run.py t4-mini-app --settings ../settings/local/settings.json
```

The files the model made and a report are in `runs/`.

- A run stops before it starts when your Claude Code would use a paid model.
- One task can use many of your 50 requests a day: the five-session app took between 39 and 158 in my tests.
- t1 and t2 start the code that the model wrote, on your computer. Use a virtual machine or Docker if you don't want that.
- My numbers in the video come from the same prompts and checks, inside Docker, where the model could run every command. Here it can only start the tests, so a score can differ a little.
- Run a task three times before you decide. Free models don't give the same result every time.
