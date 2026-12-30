# Mazda3 Philippines in 3D

An interactive 3D guide to the 2027 Mazda3 sold in the Philippines. Turn the car, see through it, and tap a part to learn what it does. You can also look up a warning light, or a fault code such as P0301 from a scan tool, and see which parts to check.

![A red Mazda3 sedan on the page, next to the choice of body, version and color, with the price](docs/showroom.webp)

**This is an unofficial project.** It is not connected with Mazda or its Philippine distributor.

## What it does

- **Set up a car:** sedan or fastback, Sport or HEV (the hybrid), seven colors, with the Philippine price.
- **See how it works:** engine, hybrid system, cornering, safety sensors and cabin.
- **Check it against Philippine roads:** flood depth and number coding days.
- **Find a fault:** 110 parts on a see-through car, 464 fault codes, symptoms and warning lights.
- **Look after it:** step-by-step jobs, the service schedule, fluids and fuses.

![The same car see-through in the workshop. The brake warning light is explained, and the parts behind it are lit up and named](docs/workshop.webp)

The car is our own model, built from published dimensions and drawings. Parts sit within a few centimeters of their real place. Use the page to find a part, not to measure one. The facts come from Mazda's owner's manual, its Philippine website and other sources that the page lists at the end. Leave airbags, seat belts, high-pressure fuel and the 24-volt system to a Mazda technician.

## Tell us what is wrong or missing

You don't need to write code. [Send us a message](https://github.com/abetoots/mazda3-ph-3d/issues/new) that says what is wrong and what is right. Add where you saw it, such as a manual page or a photo of the label on your car. GitHub calls such a message an issue, and asks you to sign in with a free account.

[CONTRIBUTING.md](CONTRIBUTING.md) lists what we miss most, and shows how to change the page yourself.

## Open the page on your computer

You need [Git](https://git-scm.com), [Python 3](https://www.python.org) and an internet connection. Download the project:

```bash
git clone https://github.com/abetoots/mazda3-ph-3d.git
```

Start a small web server in its folder:

```bash
python3 -m http.server 8000 --directory mazda3-ph-3d
```

Then open <http://localhost:8000>. On Windows, type `py` instead of `python3`. Opening `index.html` with a double click doesn't work, because browsers load the 3D car only from a web server.

## What is where

| File or folder                                | What it holds                                                                                      |
| --------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| `js/data.js`, `js/codes.js`                   | every workshop fact: parts, symptoms, warning lights, jobs, service, fluids, fuses and fault codes |
| `index.html`, `style.css`                     | the text of the chapters, and how the page looks                                                   |
| `js/show.js`                                  | the car setup and the chapters                                                                     |
| `js/shop.js`                                  | the workshop                                                                                       |
| `js/stage.js`                                 | the 3D view: loading, camera, light, and which part you tapped                                     |
| `model/`                                      | the scripts that build the car in [Blender](https://www.blender.org)                               |
| `car.txt`, `ground-fb.webp`, `ground-sd.webp` | the finished car and its shadows, written by those scripts                                         |
| `three/`                                      | [three.js](https://threejs.org), the 3D library, copied unchanged                                  |
| `test/`                                       | the checks                                                                                         |

## License

[MIT](LICENSE). You may use, change and share this project, also commercially, if you keep the notice. The license covers our code, text and 3D model. It gives no rights to Mazda's name, its trademarks or the design of its cars.

The folder `three/` belongs to the authors of three.js and of [meshoptimizer](https://github.com/zeux/meshoptimizer), and has [its own MIT license](three/LICENSE). The page loads its fonts, Hanken Grotesk and Tenor Sans (SIL Open Font License), from Google. They are not part of this repository.
