# How to help

A correct figure with its source helps most, and you don't need to write code for that.

## Report a mistake

[Send us a message](https://github.com/abetoots/mazda3-ph-3d/issues/new) and say:

1. what the page says now
2. what it should say
3. where you saw it: the manual and its page, a web address, or a photo of the label on your car

## What we miss most

- **Brake wear limits.** How thin may the pads and discs get? The page doesn't say.
- **How tight bolts must be (torque).** The figures for the oil drain plug and the spark plugs come from engines built between 2012 and 2018. Most brake and suspension bolts have no figure at all.
- **Philippine cars.** Figures marked "US manual" come from the North American workshop manual. Do they match a car sold here?
- **The 2027 Sport.** Mazda's own pages disagree about its safety features. Which ones does a delivered car have?

## Rules for facts

- **Every figure needs a source** that others can check. If there is none, leave the figure out. Don't guess.
- **Mark figures from the North American workshop manual** with "US manual", because Philippine cars may differ.
- **Use your own words.** Don't copy text, tables or drawings from a manual or a website. They belong to their owners, so we can't publish them.
- **Leave dangerous jobs to a Mazda technician:** airbags, seat belts, high-pressure fuel and the 24-volt system. Say what the part does, not how to take it apart.

## Change a fact

All workshop facts are in `js/data.js`, and the fault codes in `js/codes.js`. The comment above each table explains its fields.

You can do this in your browser. Open the file on GitHub, press the pencil and change the line. GitHub then makes a copy of the project for you and offers to send us your change. It calls this a _pull request_.

If you work on your own computer, one command finds most slips in a second, such as a part that doesn't exist. It needs [Node.js](https://nodejs.org) 20.11 or newer:

```bash
npm run check
```

## Change the page

The [README](README.md#what-is-where) shows which file does what. There is nothing to build: change a file and reload the page. Leave `three/` as it is. It holds unchanged files from version 0.187.0 of the [three package](https://www.npmjs.com/package/three).

Before you send a change, install the test tools once:

```bash
npm install && npx playwright install chromium
```

Then run all checks. They use the page in a hidden browser, like a visitor with a phone and one with a computer, and take two to seven minutes, depending on the computer:

```bash
npm test
```

Format the code the way it is now:

```bash
npx prettier@3.10.3 --write .
```

## Change the 3D car

The car is drawn by Python scripts, so you change numbers instead of pulling shapes with a mouse. You need Python 3.13, about 1.5 GB of free space, and `npm install` from the step above.

The scripts run on Linux and on Windows with an Intel or AMD processor, and on Macs with an Apple chip. On Windows, type the commands in [WSL](https://learn.microsoft.com/windows/wsl/install). Older Macs with an Intel chip can't run them, because Blender offers no package for those.

Set it up once:

```bash
python3.13 -m venv .venv && .venv/bin/pip install -r model/requirements.txt
```

After a change, rebuild the car. This takes about two minutes on a computer with four cores:

```bash
PYTHON=$PWD/.venv/bin/python model/build.sh
```

| Script                    | What it draws or does                                            |
| ------------------------- | ---------------------------------------------------------------- |
| `body_def.py`, `field.py` | the measured outline of both bodies, turned into smooth surfaces |
| `ext.py`, `rear.py`       | body panels, glass, lights and badges                            |
| `wheel.py`                | wheel and tire                                                   |
| `eng.py`                  | engine, transmission and engine bay                              |
| `chassis.py`              | brakes, suspension, steering, fuel, electrics and sensors        |
| `cabin.py`                | seats, dashboard, doors and airbags                              |
| `actors.py`               | the jeepney, rider and pedestrian                                |
| `mk.py`, `kit.py`         | shared helpers for tubes, boxes, bolts and other shapes          |
| `flip.py`                 | finds surfaces that face the wrong way                           |
| `export.py`               | adds soft shadows and writes the file                            |
| `pv.py`, `rv.py`          | quick pictures while you work                                    |

To see one group of parts without a full rebuild, run its script and take a picture. For the engine, which then shows up in `model/look.png`:

```bash
cd model && ../.venv/bin/python eng.py && ../.venv/bin/python pv.py look.png eng.pkl eng
```

Sizes are in meters: x points to the front of the car, y to its left and z up. The name of a part in the scripts is also its name in `js/data.js`. If you add, rename or remove one, change both, and `npm run check` tells you what you missed. Format scripts with [Black](https://black.readthedocs.io) 26.12.0 and `black -l 120 model`.

## Send your change

1. Press **Fork** on GitHub to get your own copy, and make a branch in it for one change.
2. Run `npm run check`. If you changed more than facts, run `npm test` too.
3. Open a pull request. Say what you changed and give the source of every new figure.

GitHub then runs the same checks on it. If this is your first change here, they start once we approve them.

We publish your change under the same [MIT license](LICENSE) as the rest of the project.
