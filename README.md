# World Simulator

A Python simulation of animals searching for food on a randomly generated planet. Each animal follows one of four behaviours, and the aim is to discover which behaviour survives the longest.

<!-- Add a screenshot or GIF of the globe and the 2D map here. Drag the image into GitHub's editor and it will insert the link. -->

## Features

- A new world of land, ocean and food on every run
- A 3D globe you can rotate by dragging with the mouse
- A flat 2D map of the same world
- A live count of the survivors for each behaviour
- A slider to change how quickly food grows back

## Behaviours

| Behaviour | Colour | How it moves |
| --- | --- | --- |
| Wanderer | Yellow | One random step at a time |
| Forager | Blue | Usually moves to the neighbouring cell with the most food |
| Conservative | Green | Moves only 40% of the time, and saves a little energy |
| Aggressive | Red | Two random steps at a time, so it covers more ground |

The simulation starts with 30 animals, each given a random behaviour. They lose energy every step, regain it by eating, and die when it runs out. An animal's colour darkens when its energy is low.

## Results

Foragers survive best when food is scarce. This table shows the share of each behaviour still alive, across 40 random worlds per setting:

| Behaviour | No food regrowth, after 1,000 steps | Default regrowth (0.15), after 3,000 steps |
| --- | --- | --- |
| Forager | 32% | 99% |
| Aggressive | 14% | 98% |
| Conservative | 13% | 52% |
| Wanderer | 9% | 86% |

At the default setting, conservative animals do worst: saving energy doesn't make up for finding less food. With regrowth at 0.5, every animal survived all 3,000 steps.

## How to run

You need Python 3 with Tkinter, which most Python installs include. On Debian or Ubuntu, install it with `sudo apt install python3-tk`.

```
git clone https://github.com/Simon-E-H/World-Simulator.git
cd World-Simulator
pip install pygame PyOpenGL numpy Pillow
python main.py
```

Three windows open: the globe, the 2D map, and the creature counts with the food slider. Close the globe window to quit.

## Built with

Pygame and PyOpenGL for the globe, Tkinter and Pillow for the map and stats windows, and NumPy for the world grid.
