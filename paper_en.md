# Neural Autonomous Flight in a Commercial Drone Racing Game: Beating Human Records from Game State and Finishing Courses from the Screen Alone

Liftoff Autonomous Flight Project · Interim report · 30 December 2026

[PDF version](paper_en.pdf) · [한국어판](paper_ko.md)

> **Abstract** We report twelve days of work, in two phases, on neural pilots that fly the commercial drone racing game Liftoff from the outside, without modifying the game. In the first phase the pilot receives the drone state that the game exports as telemetry. We built a GPU batch simulator whose physical parameters were fitted from measurement flights, trained policies in it with PPO followed by an evolution search, and timed them in the real game with the game clock. On the main course (Know It All, three laps) the policy reached 20.97 s with battery drain disabled (best human on the leaderboard: 26.97 s) and 31.87 s with battery drain enabled (best human: 41.84 s). On ten further maps it also produced real flights faster than the best human time. In the second phase the only input is the game screen. A pipeline that reads the on-screen instruments by direct computation, a perception network that reads the race line, ranges and gates from the scene, and a controller trained in the simulator finished five courses, one of which was never used to train either network. Only one of the six held-out test courses was finished, however, and speed is capped at 9 m/s, far from human times. Given the true state, the controller finishes three of four test courses, so the remaining bottleneck is mainly perception. We also report the attempts that failed, cases where errors in our measurement procedure hid the actual results, and the plan ahead.
>
> **Keywords** drone racing, reinforcement learning, simulator identification, sim-to-real gap, vision-based control, generalization

## 1. Introduction

Autonomous drone racing has reached the level of human champions in the last few years. Swift [1] won races against three world-champion-level pilots using an onboard camera, an inertial sensor and a known course map, and in video games GT Sophy [3] outraced the best Gran Turismo drivers. These results were obtained on research platforms and simulators, or through internal interfaces provided by the game studio. A game bought by ordinary users is a different setting: its physics is not disclosed, it has no interface for learning, and it runs a single race in real time.

This report describes how we built neural pilots in such a setting, Liftoff (LuGus Studios). Liftoff is a game for practising FPV drone flying, and each course has a leaderboard of human times, which gives a clear reference. We did not modify the original game and controlled it only through the joystick input path that human players use. No time was submitted to a leaderboard, because the aim was to test what is possible and not to hold a rank.

The work has two phases. Phase 1 flies faster than the best human time using the drone state that the game sends over UDP. Phase 2 flies from the game screen alone, as a human does; its goal is to finish courses that were not used in training, with lap time as a later step. At the time of writing phase 1 is complete and phase 2 is in progress. Our contributions are as follows.

- A procedure for building a parallel simulator of a game with undisclosed physics from measurement flights and extracted game data, and for accepting or rejecting it against real game flights (Sections 4.1–4.2).
- State-based policies that beat the best human leaderboard time in twelve conditions (two on the main course and ten new maps), and a search over weights on finish time alone that reduced the time further where reward-based learning had stalled (Sections 4.3–4.6).
- The structure and interim results of a screen-only pilot, with experiments that separate failures of the controller from failures of perception (Section 5).
- A record of attempts that did not help, and of cases where progress was hidden by errors in measurement and not by the model (Sections 4.7, 5.6 and 6).

## 2. Related Work

**Real drones.** Swift [1] and MonoRace [17] detect gate corners in camera images, estimate state with an inertial sensor and a filter, and fly with a small policy network. Both know the gate map of the course, and neither reports a test on unseen courses. Work that flies directly from pixels without state estimation [5] also uses images reduced to the inner edges of gates and flies the course it was trained on. A network that outputs control commands directly from images could not pass more than one gate in one study [6], and in work on acrobatic flight [7] a baseline fed raw images never succeeded on unseen backgrounds. A comparison of reinforcement learning and optimal control [2] found that learned policies did better at the limit in drone racing.

**Games.** GT Sophy [3] takes internal game state as input. Vision-based Gran Turismo agents [4,19] receive quantities such as speed and acceleration along with the image and are evaluated on the courses they trained on. Individual developers have published projects for drone games [21,22], but most of them use internal game values or report only their own numbers.

**Unseen courses.** Policies that take state as input transfer to new courses when many training courses are generated [15]. For image input, partial success rates have only recently been reported [18]. Splitting the system into a network that estimates state from the screen and a controller trained first on true state follows Learning by Cheating [8] from autonomous driving, and our phase 2 uses this structure. Collecting data again at the states the student itself visits [9] is the basis of our next step. Fine-tuning a vision policy with reinforcement learning after imitating a teacher gave higher success rates than imitation alone [16], with no test on unseen courses reported. As for how many environments visual generalization needs, a study on procedurally generated games found that, depending on the game, up to 10,000 levels were needed to close the gap between training and new levels [14]; we have about twenty background environments, those shipped with the game. Table 1 summarizes the differences in conditions. Within what we surveyed we found no published system that takes only the screen as input, flies unseen courses and also beats human times. The survey was not broad.

**Table 1.** Conditions of related systems. The last two rows are the results of this report. An asterisk marks an entry known only from its author's own report.

| System | Platform | Input during flight | Unseen courses | Reported result |
|---|---|---|---|---|
| Swift [1] | real drone | camera, inertial sensor, course map | none reported | 15 of 25 races won against 3 champions |
| MonoRace [17] | real drone | camera, inertial sensor, course map | none reported | beat 3 champions |
| Geles et al. [5] | real drone | images reduced to inner gate edges | none reported | all real-world trials succeeded |
| GT Sophy [3] | GT (game) | internal game state | trained per course | beat top drivers |
| Vasco et al. [4] | GT (game) | 64×64 image, speed, acceleration | not tested | faster than best human time |
| Green et al. [18] | simulator | gate-only image, attitude, velocity, rates | yes | 60.8 % success |
| uncrashed-autopilot [21]\* | drone game | screen (incl. instrument digits) | not measured | shorter split time on one course |
| **This work, phase 1** | Liftoff | exported drone state, course data | no (fine-tuned per map) | beats best human in 12 conditions |
| **This work, phase 2** | Liftoff | screen only | yes (1 of 6 finished) | 5 courses finished, slower |

## 3. Environment and Rules

**Connection to the game.** With a configuration file in place, Liftoff 2.0.1 sends the drone's position, attitude quaternion, velocity, angular rates, inputs, battery and motor speeds over UDP; our logs show a rate of 100 Hz. Commands go in through four axes of a virtual joystick (vJoy): throttle, yaw, pitch and roll. The flight mode is Acro, as used by human racers. The control loop runs at 100 Hz and the game reads its inputs every 1/60 s. A command takes 9–28 ms to appear as game input, depending on airframe and axis, and a further 7–11 ms to appear in the angular rates. The game and the training ran together on one PC with an RTX 4080; large training runs used four A100 GPUs of a shared server at night.

**Game data.** Gate positions, terrain height and the colliders of trees and structures were read from the game's asset bundles (87 courses, 92 races). The original game files were only read. A plugin used for restarting after a finish and for rendering frames (Section 5.7) was installed only in a copy of the game.

**Rules for a record.** Game conditions (airframe, battery drain, invincibility, rewind) are matched to those of the human record being compared, and time is taken from the official clock shown by the game. A single fast flight does not count. The same model is flown until it has finished three times, and the time is accepted only if the median of the finished flights beats the target. The game keeps a leaderboard restricted to flights with battery drain on and invincibility off (Purist) and a general leaderboard without restrictions. We targeted the top entry of each with the same airframe as that entry. Camera noise, one of the Purist conditions, was left off, so the conditions are not fully identical.

**How the work was done.** Code and experiments were written and run by a coding agent based on a language model. One person set the goals and rules, watched the game screen and supplied clues. In phase 2, after each test result, a separate model that had no working context received the logs and reviewed the direction (ten reviews in total).

<p align="center"><img src="figs/sys_en.svg" width="100%"></p>

**Figure 1.** The two phases. The phase 1 policy receives the state exported by the game; the phase 2 pilot receives only the screen. In phase 2, telemetry is used only to make training labels for perception and to score flights.

## 4. Phase 1: Flying from Game State

### 4.1 Simulator

The game runs one race in real time, so the amount of experience that reinforcement learning needs cannot be collected in the game itself. We therefore wrote a simulator in PyTorch that steps thousands of drones at once on a GPU. The state consists of position, velocity, attitude, body angular rates, thrust acceleration, and battery charge with voltage sag. Every 0.01 s the velocity is updated first and then the position. All forces are expressed as accelerations, so mass does not appear as a parameter.

Angular rates follow a target, obtained by passing the stick value through a measured table, with a first-order lag. Thrust starts from a throttle–thrust table measured at rest and has three corrections: saturation when fast rotation takes motor output for attitude control, loss of thrust with airspeed, and loss with battery charge and voltage. Drag has a term linear in speed, a quadratic term, and a term acting in the rotor plane. The battery is computed from a discharge curve with instantaneous and accumulated sag, and includes the game's rule that once a cell falls below 2.7 V thrust is cut to 5 % and does not recover. Command latency is a queue in 10 ms steps, and ground contact on the start pad and the motor lock after arming are handled by separate rules.

Collisions use the game's colliders. Boxes and capsules are unified as the signed distance function of a rounded box, convex meshes use the distance function of their hull, and concave meshes are converted to distance grids. Objects that catch the drone without being solid, such as foliage, are marked separately. The main environment contains 1,866 boxes, 328 capsules, 17 meshes and 358 foliage colliders. A gate counts as passed when the segment travelled in one step crosses the gate plane inside the opening; as in the game, gates must be taken in order and direction is ignored.

Most errors in the transferred data were exposed by real flights. On the first course three gates had been entered facing the wrong way, and trees were missing, so real flights hit them. Where convex colliders had been approximated by boxes, 65 points of human racers' trajectories lay inside walls, and we replaced the boxes with the actual shapes.

### 4.2 Airframe Measurement and Validation

The same set of measurement flights is run automatically for each new airframe. Hovering gives the hover throttle, full throttle gives maximum thrust, and full stick on each axis gives maximum rate and latency. Circles of increasing speed and straight sprints measure thrust and drag at high speed. With battery drain on, two flights to depletion are flown, one for fitting and one for checking. Table 2 lists the values.

**Table 2.** Measured airframe values. Throttle ranges from −1 to 1. The Pro 250 has a 5-cell battery, the Dquad and CL1 six cells.

| Airframe | Hover throttle | Max rate (°/s) | Max thrust (g) | Top speed (m/s) |
|---|---:|---:|---:|---:|
| Vortex 180 Mini | −0.29 | 571–665 | 8.2 | – |
| Vortex Pro 250 | −0.34 | 857–1167 | 6.0 | – |
| Dquad Fixation | −0.59 | 777–872 | 27.7 | 63.4 |
| Rotor Riot CL1 | −0.45 | 642–644 | 13.2 | 43.7 |

At first we judged the simulator by its open-loop prediction error over short windows. At low speed it predicted position after 1 s to within 0.1 m, but once the trained policy flew faster than 30 m/s the 0.5 s prediction was off by 1.14 m. Adding motor saturation, rotor-plane drag and the battery reduced this to 0.24 m (Table 3). This criterion had a limit. In a simulator built from the fit with the smallest short-window error, a policy that finished in the real game crashed after 2 s. From then on we judged by comparing lap times and per-lap battery charge of finished real flights with simulator flights of the same policy. If the real game is more than 2 % slower or 3 % faster than the simulator, or the final charge differs by more than 0.02, the airframe is measured again.

The battery condition revealed one more gap in this criterion. Because only finished flights were compared, we missed that the simulator computed the charge up to 8.2 percentage points differently, and in the first real flight the motors cut out at gate 42 of 46. After modelling the drain of the four motors separately and adding the game's 1/60 s input cadence, simulator times of one model (34.82 s, 34.93 s) and its real time (34.83 s) agreed to within 0.3 %. Crashed flights were included in the comparison afterwards.

**Table 3.** Differences between simulator and real game, before and after the model was corrected.

| Quantity | Before | After |
|---|---:|---:|
| Position after 0.5 s at high speed (Vortex 180) | 1.14 m | 0.24 m |
| Position after 1 s at high speed (Pro 250) | 1.44 m | 0.55 m |
| Charge after 3 laps (measured 0.65) | 0.07 | 0.65 |
| Height 0.4 s after launch (median of 59) | 3.75 m | 0.76 m |
| Lap time (Dquad, same policy) | 8.1 % | 1.9 % |
| Lap time (CL1, per-motor model) | – | 1.1 % |
| Charge during a race (CL1) | 8.2 pp | 1.4 pp |

### 4.3 Training

Policies are trained with PPO [10]. The action is the continuous value of the four stick axes at 100 Hz. The observation has 46 values in the body frame: velocity, gravity direction, angular rates, previous sticks, relative position and shape of the next gate and of the one after it (12 values each), distance and direction of the nearest obstacle, and obstacle distance and ground height at the points the drone will reach in 0.3 s and 0.6 s at its current velocity. With battery drain on, charge, remaining race fraction and cell voltage are added. The policy and value networks are multilayer perceptrons with three hidden layers of width 256 (ELU), about 290,000 parameters in total.

Reward is given for distance gained towards the next gate, for passing a gate, and for finishing (in proportion to a reference time divided by the achieved time); collisions and timeouts are penalized. In the stage that reduces lap time, a time penalty is applied at every step while the official clock runs, together with a clearance penalty that grows when the drone passes obstacles and gate frames closely and fast. We use 8,192 parallel environments, 32 steps per update, a discount of 0.995 and a learning rate of 3×10<sup>−4</sup> adjusted to a KL target. This PC computes 150,000 to 380,000 steps per second.

Between 20 % and 30 % of episodes start on the start pad; the rest start at random points on a path flown in advance by a rule-based pilot, with segments where failures are frequent drawn more often. Domain randomization [12] covers thrust (±6 %), rates (±10 %), drag (±40 %), latency (10–20 ms), gusts and observation noise. With battery drain on, the discount was raised to 0.9995. At 0.998 the policy looks ahead about 5 s and did not learn to allocate the battery over a 30 s race.

### 4.4 An Experiment Loop Running with Real Flights

Training and real flights run separately and do not wait for each other. Four training branches produce checkpoints, a flight runner flies them in the game in turn, and the results are used to validate the simulator and to replace branches. Two of the four branches share a configuration and differ only in random seed, which measures the size of chance. Their real times differed by 0.54 s and 0.95 s, so one branch was taken as better than another only when the gap was clearly larger. Repeated flights of the same model had a standard deviation of 0.03–0.2 s. Each time a record was reproduced, the target was reset to 97 % of it. When the finish rate dropped suddenly or three of four flights crashed, the new model and a reference model were flown alternately three times each, to decide first whether the model had become worse or the game-side conditions had changed.

### 4.5 Searching Weights on Finish Time Alone

With battery drain on, PPO stalled near 34 s (33.97 s in the game), and continued training with a larger time reward or more data became slower again. In terms of reward, one second saved is worth about 11 points while a crash at gate 40 costs about 250. If giving up a second lowers the crash risk by 4 %, that is the right choice under the reward. We therefore switched to a search in the style of evolution strategies [11] that uses neither reward nor value network and looks only at finish time. From a policy that finishes, 512 candidates are made by adding noise equal to 2 % of each layer's weight magnitude; each candidate is flown 12 times from the start pad (6,144 flights per generation, about 2 min 43 s on four A100s), and the weights are moved according to the rank of the mean finish time. Flights that do not finish receive a penalty time proportional to the gates remaining. Randomization during evaluation is much smaller than in training (thrust ±1.2 %, rates ±1.5 %). The noise size was chosen in the first generation as the largest of four values at which over 90 % of candidates finished. When the step was too large the policy hugged gate frames and the finish rate fell from 100 % to 75 %. A candidate was sent to real flight only if it finished in the reference simulator and was faster than the previous best. In all four branches the simulator mean dropped by 1.1–2.3 s within 25–27 generations (66–73 min), and the real time went from 33.97 s to 31.87 s.

<p align="center"><img src="figs/rec_en.svg" width="100%"></p>

**Figure 2.** Real game times on the main course (Know It All, three laps). The horizontal axis counts successive new bests; the dashed line is the best human time on the leaderboard. Left: the first attempt with the game's default airframe (20 December), which did not reach the human time because the airframe differed. Middle (22 December) and right (25 December): same airframe as the top entry of each leaderboard.

### 4.6 Results

**Main course.** Know It All is a three-lap course with 46 gate passages until the official time stops. With the default airframe (Vortex Pro 250) we made 215 real flights in one day (178 finished) and reduced the time from 49.83 s to 43.41 s, but the policies that were faster in the simulator used up the battery and fell on the last lap. After switching to the Dquad Fixation, the airframe of the top general entry (26.973 s), with battery drain off, a policy trained from scratch finished in the real game 20 minutes after training started (28.79 s) and passed the human time after 23 minutes (25.98 s). The best time, about 3 h 50 min in, was 20.968 s; that model finished 10 of 10 flights in 20.97–21.06 s (Figure 2).

Battery drain changes the picture. Flown with drain on, the best battery-off model crashed in all three flights at about 5 s when the voltage collapsed. We measured the Rotor Riot CL1, the airframe of the top Purist entry (41.842 s), and continued training from existing policies; the first finish came after about 17 minutes (37.12 s), and the search of Section 4.5 brought the time to 31.87 s. Five flights of that model all fell between 31.87 s and 31.94 s.

**Four ways of handling the battery.** In the battery condition, four branches with different rewards were kept separate to the end, and the best model of each was flown five times in alternation (Table 4). All twenty flights finished. The branch with no battery penalty was fastest. Mean speed was nearly equal across branches (35.0–35.3 m/s), and the difference came from path length: the fastest branch flew 1,124 m, 13–23 m less than the others. The left panel of Figure 3 shows one of its real flights.

**Table 4.** The four branches with battery drain on (five real flights each, all finished).

| What the branch learned | Best (s) | Range (s) | Charge left |
|---|---:|---:|---:|
| No battery penalty | 31.94 | 31.94–31.97 | 15.6 % |
| Penalty only near cutoff voltage | 32.38 | 32.38–32.46 | 4.5 % |
| Charge budget tied to progress | 32.43 | 32.43–32.50 | 11.6 % |
| Battery experience on another airframe | 32.78 | 32.78–32.85 | 15.4 % |

**Ten new maps.** We chose ten courses with different background environments and trained each in three stages (15–26 minutes per stage), starting from the policy of the main course. On all ten we obtained real finishes faster than the best human time (Figure 3, right), by 0.9 s to 11.9 s. Some of the human records were set with invincibility on or with other airframes, so the conditions are not fully identical. On some maps finishing is not stable (Cone Off: 6 of 15 flights).

**Transfer to other maps.** A policy is tied to the map it was trained on. Placed on the start pad of four other maps in the simulator, the final model of the main course passed no gate with any of 128 drones and hit the ground after about 0.2 s. Fine-tuning is fast: on Diskart, a policy that passed no gate right after transfer flew three laps from the start pad about 100 updates later. We have no comparison with training from scratch.

<p align="center"><img src="figs/traj_en.svg" width="32%"> <img src="figs/vs_en.svg" width="64%"></p>

**Figure 3.** Left: top view of one real game flight with battery drain on (31.97 s). Squares are gates and the star is the start. Top speed was 152 km/h and battery voltage fell from 25.2 V to 20.5 V. Right: real game times of the state-based policy and the best human time on the leaderboard. The top two rows are the two conditions of the main course; the ten rows below are the new maps (battery off). All times were taken from the game clock and none was submitted.

### 4.7 Differences Revealed by Real Flights

Table 5 lists cases where a policy that worked in the simulator failed in the real game and the cause was found. None of them was visible in metrics inside the simulator. The first two rows occur on the start pad. The game keeps the motors locked for about 0.8 s after arming, and a large pitch input while touching the ground makes the drone jump upward. Because training mostly started episodes mid-course, errors in this part appeared only when flights were launched from the pad. The last three rows concern the battery. For one of them, exploration noise reducing battery use, we did not find the cause and only compensated for it.

**Table 5.** Cases in phase 1 where a policy that finished in the simulator failed in the real game, and what was changed.

| Observed in the real game | Cause | Change |
|---|---|---|
| Flip right after takeoff (105° tilt at 2.65 s) | In the simulator the drone left the pad at once and rotated early; the game locks the motors for about 0.8 s, then rotates by the stick held at that moment | Ground contact and motor lock rules; the corrected simulator reproduces the flip (103°) |
| Crash before the first gate (12 of 59 flights) | A large pitch input on the ground throws the drone upward at 5–12 m/s | Pad kick term; first-gate failures of the old model in the simulator rose from 1 % to 33 % |
| Repeated hits on trees and foliage | The training environment lacked colliders for foliage and concave structures | Foliage colliders added, with a clearance penalty within 1.5 m |
| Hits on gate frames | The policy passed 12 cm inside the edge of a 10 m gate in training and 0.3–0.5 m further out in the game | Gates shown 0.2–0.5 m narrower during training |
| Hit on the same object on the last lap, path shifted by 5 m | At 20–30 % charge, maximum thrust was 8–12 m/s² below the simulator | Thrust curve against charge refitted |
| 88–97 % finishes in training, battery empty in the game | Flying with exploration noise drains 25–30 % less battery (cause not found) | Drain multiplied by a factor proportional to the noise size during training |
| All 9 real flights of the four branches crashed | Discount 0.998 (horizon about 5 s) is short for battery allocation; mid-course starts had too much charge | Discount 0.9995 (about 20 s); starting charge tied to progress |

## 5. Phase 2: Flying from the Screen Alone

### 5.1 Problem and Rules

The phase 2 pilot uses only what the game shows on screen. Liftoff's first-person view carries instrument overlays in addition to the scenery (Figure 4). The rule is that everything a human can see may be used and nothing that is absent from the screen is supplied. The flight program is split into a process that receives only the screen and a process that uses telemetry only for scoring and logging. The sticks the pilot itself sent in the previous step are known to it and are part of the input. Solo tests are flown with invincibility off.

Test courses were set aside in advance. In every background environment at least one course is excluded from all training (14 courses). Six further courses are reserved for decisions during development, and five environments whose backgrounds are entirely new are reserved for the final test. Training does not start if a test course appears in a training list. This safeguard was added after a real leak: one version of the perception network had learned 928 frames from test maps, which we found late, and its results on those maps were removed.

A flight ends as a finish when the game shows its result screen. Otherwise it ends when the drone has been still for 3 s, has not passed a gate for more than 60 s, or telemetry has been lost for 5 s. The score is the number of gates passed. The time from receiving a frame to sending the sticks and the interval between frames are logged for every flight. The rule is to exclude flights where processing fell behind, but the frame-interval criterion (95 % within 25 ms) was often exceeded, in 56 of 73 flights after the new stop rule, and these flights were kept. Telemetry is used for this judgment and is not passed to the piloting process.

<p align="center"><img src="figs/screen.jpg" width="560"></p>

**Figure 4.** The screen as the pilot sees it (a frame from a screen-only finish of Pole Position). ① compass ② altitude and speed digits ③ dotted horizon line ④ white ring pointing to the next gate ⑤ horizontal hatching that fills the opening of the next gate ⑥ green race line (a game option) ⑦ stick display.

### 5.2 Failure of Direct Screen-to-Stick Imitation

We first trained a network to output sticks directly from the screen by imitating the phase 1 policy. A model imitating the fastest policy passed no gate. The screen arrives about 50 ms late, and at 200 km/h the drone moves 3 m in that time. We trained a slower teacher flying at about 17 m/s and switched to an airframe with the camera tilted at 25°, but the student stopped at two or three gates. Injecting one kind of error at a time into the policy input in the simulator showed the reason. The mean number of gates passed in 40 s was 24.3 without error, 1.7 with error in velocity alone, 4.6 with 10° of error in gate direction, and 0.8 with all errors together. Estimating all the quantities needed for control from the scenery at once did not give enough precision.

### 5.3 Structure

We therefore separated the part that reads state from the screen (the "eye" in the project) from the controller that turns these values into sticks (the "hand"); see the lower half of Figure 1. The controller input has 63 values: velocity, gravity direction and angular rates (9), previous sticks (4), relative position and shape of the next gate (12), directions to four points on the race line 6, 12, 20 and 32 m ahead (12), distance and direction of the nearest surface with clearance 0.3 s and 0.6 s ahead (6), height (3), two constants, and free distance in 15 forward directions (0°, ±25°, ±50° horizontally; 0°, ±20° vertically).

**Reading the instruments.** Attitude and speed are read from the instruments and not from the scenery. The dotted horizon is found by matching the layout of its 12 dots against the screen over a range of tilts and heights. Nothing is learned in this step, and the median error is 0.4°. A convolutional network reading the same quantity from scenery was off by 27° on unseen scenery. Speed and altitude digits are read by a small classifier. A small recurrent network takes the time series of horizon, speed, altitude and own sticks and estimates the velocity vector and angular rates. It never sees scenery, so its accuracy holds when the map changes: on a map not used in its training the median error was 2.8° in direction of travel and 0.6 m/s in speed (12–19° with the previous method). The game marks the opening of the next gate with horizontal lines spaced at 1/80 of the screen height. Spacing and phase are fixed on the screen, so the gate region is obtained by extracting that one periodic component. The hatching disappears within 7 m of the gate (Figure 5). All of these cues were first pointed out by the human watching the screen.

<p align="center"><img src="figs/hatch.jpg" width="560"></p>

**Figure 5.** Three frames 0.2 s apart on the approach to a gate. The opening of the next gate is filled with horizontal hatching, which disappears at close range. The white ring in the middle is the screen centre and the vertical dotted lines are the tilt scale.

**Scene network.** Quantities that must be read from the scenery are left to a neural network. It takes the current 768×432 frame reduced to 384×216 together with the luminance of the frames 0.03 s and 0.1 s earlier, and outputs, per image location, the position of the race line, the distance to objects and ground, the distance to the gate, and the height above ground. For distance it shifts the earlier frames by the ego-motion read from the instruments and selects among 16 candidates, so that it does not depend on the appearance of a single frame. Labels are computed from telemetry positions and a distance table built from the game colliders, so no manual labelling is needed. The current version was trained for 65 minutes on frames from 344 flights on 27 maps (about 6.77 million samples). On stored frames from courses not used in training, its race line direction error is 4.5° at 6 m ahead and 6.3° at 32 m, and its height error is 0.30 m. Its weakest output is distance to the gate: 12 % error on trained maps and 35 % on average on unseen courses.

Direction and shape of the gate come from a separate branch that receives the hatching map and magnified crops around the white ring. Training of the perception networks used virtual camera rotations, horizontal flips, brightness and colour changes and partial occlusion, and drew segments where student and teacher controls diverged strongly more often. The number of frames differs greatly between maps, so the share of any one map was capped.

**Controller.** The controller is trained with the same PPO as in phase 1, with three differences (Table 6). First, it trains on 46 or more courses at once (280,000 drones on four A100s at about 2 million steps per second; a representative model saw 12.4 billion steps in 122 minutes). Second, noise imitating perception errors is added to its input: drift and bias that persist for about 0.3 s, brief loss of the gate, late notice that the target gate has changed, and absence of the race line (30 %), with magnitudes fitted to perception errors measured in real flights. The value network receives error-free values [20]. Third, speed is capped at 9 m/s. Observation and control latency are also varied within 0–40 ms. Small penalties were added for letting the next gate leave the camera's field of view and for straying more than 0.5 m from the race line.

**Table 6.** Training setup of the phase 1 policy and the phase 2 controller.

|   | Phase 1 policy | Phase 2 controller |
|---|---|---|
| Input | 46–49 game state values | 63 values; in training, true values with noise imitating perception error |
| Hidden layers | 256×3, ELU | 256×3, ELU |
| Courses | one (fine-tuned per map) | 46 or more at once |
| Parallel envs | 8,192 | about 280,000 |
| Discount | 0.995–0.9995 | 0.995 |
| Value input | same as policy | error-free values |
| Speed | no cap (mean 35 m/s) | capped at 9 m/s |
| Example | first real finish after 20 min | 122 min, 12.4 billion steps |

**Execution.** Frames arrive at 60 per second, and the median time from receiving a frame to sending sticks is 10–15 ms. The frame itself is about 45 ms behind the state inside the game. The system is sensitive to latency. Given the true state, the controller passed all 49 gates of one test course twice, but with 40 ms of added delay it stopped at gate 10 in one of two flights. When the GPU was shared with another computation and the time to sticks rose to 34–43 ms, the pilot fell after passing no gate or one.

### 5.4 Results

From 27 to 29 December we made 902 flights in the real game (19.5 hours of flight time), of which 394 were flown from the screen alone without assistance. There were 36 finishes on five courses. The first was Diskart, a training course (61 gates, 139.5 s), followed by Pole Position, a course excluded from all training (55 gates, 220.8 s). The Underground Scene (28 gates) was also finished while it was held out as a test course, but by then it had been flown many times for diagnosis, so we do not count it as an unseen-course result. In the most recent decision flights one model finished four courses twice each, eight of eight (Pole Position 373.7 s, Diskart 201.1 s, Stick Time 181.0 s, Underground 124.5 s). The 36 finishes are a total over different models and rules and cannot be read as a success rate.

The criterion set in advance was to finish three of six test courses, and the result is one (Table 8). On the other five, 52 screen-only flights produced no finish. The final test on environments with entirely new backgrounds has not been run. Speed also differs greatly: the screen-only pilot takes 124.5 s for Underground, where the state-based policy takes 19.7 s.

**Table 7.** Progress of phase 2. All finishes were flown from the screen alone with invincibility off.

| Date | Change and result |
|---|---|
| 27 Dec | Screen-to-stick imitation dropped; perception and control separated. With true values the controller passes 46/46 gates of Know It All in the real game |
| 27 Dec, night | Ego-motion computed from the instruments. First finish of Diskart (training course) |
| 28 Dec, morning | Controller retrained in a simulator with the lift term. Pole Position finished (test course); Know It All in 86.5 s |
| 28 Dec, day | Label checks (rounding, 45 ms), input definitions aligned, scene network with per-location outputs |
| 29 Dec, early | Stable fine-tuning, new stop rule. Underground finished; Pole Position finished four times in a row |
| 29 Dec, day | New scene network. One of six test courses finished: below the criterion |
| 29 Dec, night | Training frames rendered by the game's renderer |

**Table 8.** Screen-only results per course (up to noon on 29 December, after the new stop rule). Error rates are the share of flight frames in which perception missed the race line or was off by more than 15°, and the share in which gate direction was off by more than 20°. Flight counts include only flights for which these rates were measured.

| Course (gates) | Role | Finished/ flights | Race line error (%) | Gate error (%) |
|---|---|---:|---:|---:|
| Diskart (61) | training | 2/2 | 1 | 3 |
| Stick Time (37) | practice† | 2/2 | 23–25 | 3–5 |
| Underground (28) | practice‡ | 5/12 | 10–13 | 2–5 |
| Pole Position (55) | test | 5/5 | 6–10 | 1 |
| Railline (39) | test | 0/4 | 2–12 | 7–11 |
| Front Porch Frenzy (46) | test | 0/9 | 18–40 | 4–28 |
| The Biggest Yet (70) | test | 0/3 | 22–28 | 3–4 |
| Race Around The Rafters (39) | test | 0/13 | 20–52 | 5–23 |
| Under Pressure (31) | test | 0/10 | 38–65 | 17–84 |

† Not in the training set of the perception network at the time; the controller had practised it in the simulator. ‡ Originally a test course, reclassified after repeated diagnostic flights.

### 5.5 Is the Controller or Perception the Obstacle?

To tell whether a failed screen-only flight was caused by perception or by control, we ran diagnostic flights in the real game in which some or all of the perception outputs were replaced by exact values computed from telemetry. These flights are not counted as finishes. On four test courses that the pilot could not finish from the screen, the controller with all values exact finished three (five of eight flights; Figure 6). On the remaining course, Front Porch Frenzy, it stopped at the eighth gate in all five flights even with exact values; that gate requires passing a 0.6 m wide gap. So perception is the obstacle on three of the four courses and control on one.

Replacing only one group of perception outputs (gate, ego-motion, race line, or distance and height) did not produce a finish on any course. On Railline (39 gates), for example, the pilot passed 4–14 gates from the screen alone, 14 and 14 with exact gate values, 13 and 14 with exact ego-motion, 26 and 33 with an exact race line, and 7 and 33 with exact distance and height. Errors in several quantities combine; no single one is the cause. The error rates in Table 8 point the same way but do not fully explain which courses are finished: Stick Time was finished with a race line error of 23–25 %, and on Railline the number of gates passed did not change after perception error decreased. How much perception error the controller tolerates appears to be a problem of similar size.

<p align="center"><img src="figs/diag_en.svg" width="560"></p>

**Figure 6.** Share of gates passed on four test courses (two flights each): flights where the controller received the perception outputs (screen only) and diagnostic flights where it received exact values computed from telemetry.

### 5.6 What Helped and What Did Not

Table 9 lists changes whose effect was confirmed by measurement. Half of them corrected labels or rules, not the model. The distance labels used to train perception were rounded to 0.5 m cells, so at a height of 0.83 m the network was taught that the ground was 0.4 m away, and screen and telemetry timestamps were offset by 45 ms. An input with the same name, the nearest object, was computed with different meanings in controller training and in real flight. The largest effect came from the rule that ends a flight. A rule ending the flight after 12 s without a gate, together with a ground-contact check, had cut 86 of 124 solo flights on our side and not in the game. Of the 98 flights ended by the 12 s rule, 28 were approaching the next gate. After the rule was changed to rely on the game's result screen, the same model finished Pole Position four times in a row.

One missing piece of physics was also found. When the sticks are moved abruptly the drone rises even at minimum throttle, and the simulator had no such force. After adding to thrust a term proportional to the 1.5th power of angular acceleration that vanishes at high throttle, ΔT = k·|ω̇|<sup>1.5</sup>·(1−c)<sup>8</sup>, the controller with exact values went from 1 gate to 5–18 gates on a course with a low ceiling.

Many attempts had no effect or could not be judged (Table 10). The recurring pattern is that a metric on stored frames or in the simulator improves while real flight stays the same. When separate networks for the race line or for distance were attached, the error fell but processing time rose from 13–23 ms to 20–40 ms, which cancelled the gain. A public monocular depth model [13] detected thin objects far better, but in alternating flights most of the difference came from a single flight and no decision could be made.

**Table 9.** Changes in phase 2 confirmed by measurement. The first four change the model or its input; the last five correct labels, rules or execution.

| Change | Quantity | Before | After |
|---|---|---:|---:|
| Ego-motion computed from horizon, speed and altitude display | Direction-of-travel error on an unseen map | 12–19° | 2.8° |
| Lift under abrupt stick input added to the simulator | Gates passed on the low-ceiling course (controller with exact values) | 1, 1, 1 | 5–18 |
| Optimizer state reset when fine-tuning the controller | Crashes per 1,000 steps right after resuming | 3.18 | 0.39 |
| Same computation of "nearest object" in perception and controller | Error in distance / direction to nearest surface | 0.75–2.1 m / 74–156° | 0.18–0.33 m / 13–16° |
| Rounding error in distance labels fixed | Ground-distance label vs. actual height | about 0.4 m | ≤ 0.02 m |
| 45 ms screen delay applied to labels | Race line label vs. screen | 2.3–2.6° | 0.7–1.4° |
| Height labels taken from the actual floor, not the terrain | Height error on an indoor course (Rafters) | 4.88 m | 0.34 m |
| Stop rule replaced by the game's result screen | Solo flights cut by our own rule | 86 of 124 | – |
| Inference path merged into one GPU graph | Time from frame to sticks | 40 ms | 13 ms |

**Table 10.** Attempts in phase 2 that had no effect or could not be judged.

| Attempt | Metric on stored frames or in the simulator | Real game flight |
|---|---|---|
| Imitation from screen directly to sticks | 70–95 % of the teacher's stick magnitude on trained flights, 20 % on unseen flights | 0–3 gates |
| Repeated training of perception on frames from seen maps | Lower error on seen maps | No change on unseen courses |
| Separate network for the race line | Race line error 22.6° → 8.4° | No change |
| Separate network for distance | Log distance error 0.57 → 0.36 | Same or worse; processing 20–40 ms |
| Height corrected with the altitude digits | – | No difference over 36 flights with and without |
| Large speed penalty (coefficient 0.3) | Finish rate on the low-ceiling course 17 % → 0 % | Not adopted |
| 21 "reachable distance" values added to the controller input | Simulator score on untrained courses 0.28 → 0.47 | 14, 5, 2, 8 gates on four test courses, as before |
| Public monocular depth model [13] fused into distance | Thin objects detected 37 % → 72 % | 57 vs. 81 gates in total; undecided |
| Gate position accumulated over frames | Distance accuracy within 60 m 48 % → 50 % | Not attached |

### 5.7 Frames Rendered by the Game

Training frames for perception had to be collected by real flight, which was slow: about 60,000 frames in 44 minutes, or 22 per second. To remove this limit, a plugin in the game copy makes the game's renderer draw the view from camera poses that we supply. It does not touch flight or race state and delivers 200–425 frames per second. The game does not draw the instruments in these frames, so we overlay them ourselves. At first the gate hatching was missing in the rendered frames; the human noticed this by looking at the two images side by side. Before the hatching was added, gate distance error on rendered frames was almost twice that on real frames (a factor of 2.75 against 1.41), and afterwards it was the same (1.37). Measured with the same perception network on real and rendered frames, gate direction error was 10.5° and 10.5°, race line error 6.3° and 6.6°, and height error 0.66 m and 0.60 m (Figure 7). Whether a network trained on rendered frames performs equally on real frames is being tested now and there is no result yet.

<p align="center"><img src="figs/paint.jpg" width="560"></p>

**Figure 7.** Real flight frames (left) and frames rendered by the game for the same poses (right). Rendered frames have no instruments, which are overlaid separately.

## 6. Discussion

**Simulator scores and real flight.** In both phases, scores in the simulator did not stand in for real results. In phase 1 there was a day when the simulator time fell from 56 s to 36 s while the real time stayed near 45 s. In phase 2 the simulator's finish rate on unseen courses was several times higher than the real one at some stages and several times lower at others. Models with lower perception error on stored frames repeatedly failed to fly better. Models were therefore adopted only on the basis of real game flights. This is expensive: one comparison takes 13 real flights and about 45 minutes.

**Scale.** In phase 1, the training behind one airframe's record was about 4 billion steps in one evening, a little over a year of flight time. In the battery condition, 215 real game flights had been made by the time the record reached the 33 s range. Phase 2 used 902 real flights in three days, yet each course was flown only 1–17 times under a given setting. The screen-only pilot flies slowly, so one flight takes 2–6 minutes, and the game runs a single race, so flights cannot run in parallel.

**Spread.** Screen-only flights vary widely for the same model on the same course. On one test course, six flights with the same setting passed between 0 and 26 gates. Several early conclusions drawn from two flights each were later reversed. We now change one thing at a time, alternate the same number of flights on the same courses, fix the criterion beforehand, and close each comparison as adopted, rejected or undecided. The two phase 1 branches that differ only in seed serve the same purpose.

**Checking the measurement first.** The cases in Section 5.6 show that when results were poor, labels, input definitions and judging rules should have been examined before the model. Of the ten independent reviews, the one with the largest effect concerned the test rule and not the model.

**Shortcuts created by penalties.** Three times a penalty that accumulated at every step taught the policy to end the episode early. A battery budget penalty in phase 1 brought the training finish rate from 0.7 to 0.03, and the speed penalty in phase 2 brought the finish rate on the low-ceiling course to 0. In both cases the penalty grew with flight time and crashing early became cheaper. Dropping reward in favour of finish time in Section 4.5 avoided the same problem. Before adding a penalty we had to check that it always stays smaller than the reward for moving forward.

**Cues seen by the human.** Several steps forward in phase 2 came from markings a person found while looking at the screen: the horizon with the speed and altitude digits, the gate hatching, and the race line. Markings the game draws for human pilots are easier to read than scenery and do not change with the map. When a value has to be estimated from the screen, checking whether a marking for it is already drawn should come before training a network.

**Division of work between human and agent.** The agent ran most experiments unattended, but many of the findings that changed direction came from human observation. In phase 1 the human identified the foliage collisions from flight video, the errors in gate direction and wall shape, and the omission of crashed flights from validation. The agent's judgment tended to be drawn towards the latest result and the tools already built, and reviews by a separate model given only the logs corrected this several times. Reviews were also wrong at times: the second review named height estimation as the main cause of crashes, and the next experiment refuted it.

**Limitations.** First, samples are small. Phase 2 has 1–17 flights per course and no statistical tests were made. Second, "unseen course" has a narrow meaning here: the six test courses have new layouts, but their background environments appear in training. Third, "screen only" describes flight time. Perception labels and controller training used telemetry and course data extracted from the game, and 40 % of the perception training frames are synthetic rooms drawn by computation. Fourth, the comparison with human records in phase 1 matches the conditions shown on the leaderboard, which on some maps are not fully identical; no time was submitted. Fifth, the phase 2 flight model is not yet packaged as a single file, and some settings remain in the runtime environment.

## 7. Plan

We intend to address two things first: decisions are slow, and the training frames for perception are concentrated on places where the teacher flew well. The same flights are currently being used to train perception once on real frames and once on rendered frames, and the errors on real frames will be compared; if they differ by less than 10 %, rendered frames will be used for training. Once that is confirmed, we will connect the simulator's physics to the game's renderer to obtain an environment in which the screen-only pilot flies virtually. In it, perception will be retrained on frames from the places the pilot actually goes, including places off the line [8,9], and models will be chosen by the share of gates passed in virtual flight and then confirmed in the real game. Virtual flight will be trusted if the current model's virtual results rank the courses in the same order as its real results and differ by less than 15 percentage points on average. If virtual flight does not reproduce real results, rendered frames will serve only as training data and decisions will be made by real flight. The next items are a comparison in which gates are read as regions and corners and accumulated over frames, in place of a direct distance estimate, and a controller retrained on newly measured perception errors. Tests will be run once, in the real game, with a frozen model, and claims about unseen maps will rest only on the five final test environments. The last goal is to beat human times from the screen alone. Since humans also practise a course before setting a time, we are considering a slow first lap in which the pilot builds its own map of the course, followed by further training on that course with that map.

## 8. Conclusion

In a commercial game with undisclosed physics, a simulator fitted from measurement flights and reinforcement learning produced flights faster than the best human on the leaderboard. This took a few hours per airframe, most of them spent finding and removing differences between the simulator and the real game. Flying the same game from the screen alone is much harder. A structure that reads the instruments by computation and separates perception from control finished five courses, but only one of six held-out test courses, at about one sixth of the speed of the state-based policy. The controller finishes most test courses when given exact values, so the next work is to reduce the error of perception on unseen courses and to build a controller that tolerates that error.

## References

1. E. Kaufmann, L. Bauersfeld, A. Loquercio, M. Müller, V. Koltun, D. Scaramuzza. Champion-level drone racing using deep reinforcement learning. *Nature* 620, 982–987, 2023.
2. Y. Song, A. Romero, M. Müller, V. Koltun, D. Scaramuzza. Reaching the limit in autonomous racing: Optimal control versus reinforcement learning. *Science Robotics* 8(82), 2023.
3. P. R. Wurman et al. Outracing champion Gran Turismo drivers with deep reinforcement learning. *Nature* 602, 223–228, 2022.
4. M. Vasco, T. Seno, K. Kawamoto, K. Subramanian, P. R. Wurman, P. Stone. A super-human vision-based reinforcement learning agent for autonomous racing in Gran Turismo. *RLC*, 2024. arXiv:2406.12563.
5. I. Geles, L. Bauersfeld, A. Romero, J. Xing, D. Scaramuzza. Demonstrating agile flight from pixels without state estimation. *RSS*, 2024. arXiv:2406.12505.
6. A. Loquercio et al. Deep drone racing: From simulation to reality with domain randomization. *IEEE Trans. Robotics* 36(1), 2020. arXiv:1905.09727.
7. E. Kaufmann et al. Deep drone acrobatics. *RSS*, 2020. arXiv:2006.05768.
8. D. Chen, B. Zhou, V. Koltun, P. Krähenbühl. Learning by cheating. *CoRL*, 2019. arXiv:1912.12294.
9. S. Ross, G. Gordon, D. Bagnell. A reduction of imitation learning and structured prediction to no-regret online learning. *AISTATS*, 2011.
10. J. Schulman, F. Wolski, P. Dhariwal, A. Radford, O. Klimov. Proximal policy optimization algorithms. arXiv:1707.06347, 2017.
11. T. Salimans, J. Ho, X. Chen, S. Sidor, I. Sutskever. Evolution strategies as a scalable alternative to reinforcement learning. arXiv:1703.03864, 2017.
12. J. Tobin et al. Domain randomization for transferring deep neural networks from simulation to the real world. *IROS*, 2017.
13. L. Yang et al. Depth Anything V2. *NeurIPS*, 2024. arXiv:2406.09414.
14. K. Cobbe, C. Hesse, J. Hilton, J. Schulman. Leveraging procedural generation to benchmark reinforcement learning. *ICML*, 2020. arXiv:1912.01588.
15. H. Wang, J. Xing, N. Messikommer, D. Scaramuzza. Environment as policy: Learning to race in unseen tracks. *ICRA*, 2025. arXiv:2410.22308.
16. J. Xing et al. Bootstrapping reinforcement learning with imitation for vision-based agile flight. *CoRL*, 2024. arXiv:2403.12203.
17. S. Bahnam et al. MonoRace: Winning champion-level drone racing with robust monocular AI. *Science Robotics*, 2026. arXiv:2601.15222.
18. J. Green, J. Xing, N. Messikommer, A. Romero, D. Scaramuzza. Bridging performance and generalization in reinforcement learning for agile flight. arXiv:2606.27348, 2026.
19. R. Imamura, T. Seno, K. Kawamoto, M. Spranger. Expert human-level driving in Gran Turismo Sport using deep reinforcement learning with image-based representation. arXiv:2111.06449, 2021.
20. L. Pinto, M. Andrychowicz, P. Welinder, W. Zaremba, P. Abbeel. Asymmetric actor critic for image-based robot learning. *RSS*, 2018. arXiv:1710.06542.
21. uncrashed-autopilot. Technical report: a drone that races by sight. github.com/ashokrajdhole/uncrashed-autopilot, 2026. Self-reported.
22. haltere. github.com/skulitom/haltere. Self-reported.
