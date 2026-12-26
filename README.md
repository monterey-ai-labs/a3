# open a3

A humanoid for $1,129.40 in parts. Pose it in 3D, look inside, and see every part, its price and where to buy it.

**[Open it](https://opentoken-projects.vercel.app/a3/)** · **[On OpenToken](https://opentoken2.vercel.app/p/a3)**

Want to change something? Fork it and open a pull request. If it works in the browser, it merges by itself and is live a couple of minutes later. More in [AGENTS.md](AGENTS.md).

This is the 3D model and parts list from the post. It’s a design study built on Nori Robotics’ A3, and nothing here has been built or tested. Prices and delivery dates are from 17 December 2026.

## Where things are

Plain JavaScript and three.js. No build step.

| | |
|---|---|
| `main.js` | the robot’s new bodywork, the parts inside, the poses, the camera and the parts table |
| `robot.json` | the shape and joints of Nori’s A3, simplified |
| `parts.json` | every part with its price, shop and delivery dates |
| `style.css` | how the page looks |
| `tools/a3film/`, `tools/a3call/` | the Blender scripts behind the two films in the post. The rigged robot is in `tools/a3film/open-a3.glb`. The stock footage isn’t included |

## Licence: not for commercial use

The robot’s shape is adapted from the [Nori A3 robot description](https://github.com/Nori-Robotics/nori_description) by Nori Robotics, [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). We simplified the meshes, replaced the head, chest and base covers, and swapped the lift for drawer slides. So this whole project has the same licence: share and change it with credit, under the same terms, and not commercially. Nori’s meshes are approximations, not printable parts.

[three.js](https://threejs.org) r187 in `lib/` is MIT. The shops’ product photos on OpenToken aren’t in this repo. Not affiliated with Nori Robotics.
