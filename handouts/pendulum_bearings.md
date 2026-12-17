# Updating the pendulum bearings

Dec 16, 2026 · @Nino

## The pivot today

The pendulum turns on a steel shaft held by 2 ball bearings in a printed bearing block on the side of the carriage, about 50 mm from its center (build guide, section 8.2). The AS5600 board sits in the same block, 1-2 mm from a diametric magnet glued to the shaft end. The build guide never fixed the shaft and bearing sizes, so record yours before you order anything.

The pivot's friction enters the model as two numbers on `pend_hinge` in cartpole.xml: `damping` (viscous, grows with speed) and `frictionloss` (dry, constant). The free-swing fit gave damping = 7.03e-5 N m s. But the 9 Dec 2026 swing-up run lost energy as if damping were about 5 times that, and the swing-up network (measured\_v3) was trained for 3.5-7 times the fit to match. Lower-friction bearings only help if the bearings are what eats that energy, so the first step is a test, not a purchase.

## Diagnose first: bearings or air?

The free-swing fit uses swings of 3-30°, where the pendulum is slow. A swing-up runs at several rad/s, where air drag on the end mass grows with the square of speed. Two short tests, about 15 minutes in all, tell the two apart.

1. **Large release.** Run `python test_swing.py --port COM5` as in section 10.3.1, but lift the pendulum to about 150° instead of 20°. Keep the log. Compare its decay with the simulation started from the same angle, using the fitted damping and frictionloss.
2. **Hand feel.** Take the rod off the shaft. Turn the shaft slowly between two fingers, then flick it. Note any notchy spots, a gritty feel, or a shaft that stops dead within a turn.

| What you see | What eats the energy | What to do |
| --- | --- | --- |
| Real and sim agree at small swings but the real one loses much more above \~90° | Air drag on the end mass (or rod) | New bearings won't fix it. Make the end mass compact and round, or add drag to the model |
| Real loses more than sim at every amplitude, decay looks exponential | Viscous bearing drag: grease, contact seals | Bearing swap (next sections) |
| The swing stops dead from a few degrees, decay is a straight line | Dry friction: seals, preload, a bent shaft, misaligned bearings | Bearing swap, and check the block's alignment |
| Shaft feels notchy or gritty by hand | Damaged or dirty bearing | Replace the bearings |

The tests can point to both causes. In that case do the swap and fix the end mass, then measure once at the end.

## Choosing bearings

Keep your current shaft diameter and change the seals and the grease, not the size. At pendulum speeds almost all the friction comes from contact seals and thick grease, not the balls. A precision grade or ceramic balls add little here.

What matters, in order:

1. **Seals.** Rubber contact seals (suffix 2RS or RS) rub on the inner ring and add both dry and viscous drag. Metal shields (ZZ) don't touch it. Open bearings have neither. Pick ZZ, or open if the rig stays indoors and clean.
2. **Lubricant.** Factory grease is the main viscous drag. Rinse it out in isopropyl alcohol, let it dry, and add one drop of light instrument oil per bearing. Never run them dry.
3. **Size.** For the same bore, a thinner bearing has less seal rubbing and less grease. A 688 (8 × 16 × 5 mm) turns more freely than a 608 (8 × 22 × 7 mm).
4. **Fit and preload.** Let one bearing locate the shaft axially and the other float. Clamping both hard adds preload, which shows up as dry friction.

| Shaft (mm) | Standard bearing (bore × OD × width, mm) | Thin-section option (mm) |
| --- | --- | --- |
| 8 | 608ZZ (8 × 22 × 7) | 688ZZ (8 × 16 × 5) |
| 6 | 626ZZ (6 × 19 × 6) | 686ZZ (6 × 13 × 5) |
| 5 | 625ZZ (5 × 16 × 5) | 685ZZ (5 × 11 × 5) or MR105ZZ (5 × 10 × 4) |
| 4 | 624ZZ (4 × 13 × 5) | MR84ZZ (4 × 8 × 3) |

If the new bearing has a different outside diameter, reprint the bearing block with the new bore. Keep the two bearings as far apart as the block allows: the rod hangs outside them and loads them sideways. Buy 4 so you have spares to compare.

Open question: which shaft diameter and bearing part number does the rig use now?

## Swap procedure

The swap takes about 30 minutes plus drying time. The encoder must be re-checked and re-zeroed afterwards, because the magnet may move.

1. Keep the logs from both diagnosis runs (20° and 150° release) as the before-swap baseline.
2. Send `off` so the driver is disabled and the cart is free. Unplug the 24 V supply.
3. Take the rod off the shaft. Unbolt the bearing block from the carriage, with the AS5600 board still on it.
4. Press the shaft and bearings out. Push on the inner ring when pushing the shaft, and on the outer ring when pushing a bearing from the block. Don't knock the magnet off the shaft end.
5. Prepare the new bearings: rinse out the grease in isopropyl alcohol, let them dry, then add one drop of light oil each. Spin each one by hand: it should coast smoothly for several seconds.
6. Press the bearings into the block, outer ring only. Slide the shaft in. Locate it axially at one bearing only, with a shoulder, collar or circlip, and leave the other free to float.
7. Check by hand: the shaft should turn with no notch and no end play you can feel.
8. Bolt the block back on the carriage. Check the magnet is centered and 1-2 mm from the AS5600. Refit the rod so it swings a full circle without hitting anything.
9. Power up and run `enc`. It must report `magnet ok` with no i2c errors while you turn the pendulum a full circle (build guide, section 8.4).
10. Let the pendulum hang still and run `zero_pend` to store the new hanging zero. If the balancer settles with a steady lean, update `THETA_TRIM` as in the firmware reference.

## Re-measure pivot friction

Repeat the section 10.3.1 free swing with the new bearings, then the large release, and compare both with the baseline. You get two numbers: the small-swing fit, and the factor the swing-up needs on top of it.

1. Small swings: `python test_swing.py --port COM5`, lift to about 20°, then `python fit_swing.py logs/swing_real.csv logs/swing_sim.csv --mass <your kg> --lcg <your m>`. Note the printed I, damping and frictionloss.
2. Check I against the old fit. The bearings barely change the inertia, so a different I means the rod or magnet moved.
3. Put the new damping and frictionloss on `pend_hinge` in cartpole.xml, run `test_swing.py --sim` and `fit_swing.py` again, and check the sim now decays like the real log.
4. Large swings: repeat the 150° release. In the simulation, scale the pivot damping until the sim's decay matches the real one. That scale is the new energy-loss factor (it was about 5 with the old bearings).

Record the results in one place:

| Quantity | Old bearings | New bearings |
| --- | --- | --- |
| I about the pivot (kg m²) | from your 10.3.1 fit |  |
| pend\_hinge damping (N m s) | 7.03e-5 |  |
| pend\_hinge frictionloss (N m) | from your 10.3.1 fit |  |
| Large-swing factor on damping | about 5 |  |

If the large-swing factor stays near 5 while the small-swing damping drops, the extra loss is air drag, as the diagnosis table predicts.

## Update the model and controllers

The swing-up controllers are the ones a bearing change breaks; the balancers mostly don't care. The swing-up pumps energy against the pivot loss it was trained or tuned for, so less loss means it arrives at the top too fast. That is the same over-spin seen on 9 Dec with the network trained on the wrong pendulum.

| Controller | Uses pivot friction? | After the swap |
| --- | --- | --- |
| PID and LQR balancers | No. The design model is le θ'' = g sin θ − a cos θ, with cart acceleration as input | Keep the gains. Re-run one balance test; a smaller limit cycle or steady lean is likely with less dry friction |
| NN balancer (v3, v4 candidate) | Yes, as a training range: damping ×0.5-2 and frictionloss 1e-4 to 4e-4 N m | If the new values fall inside that range, test as is. Below it, retrain with the new nominal values |
| NN swing-up (measured\_v3) | Yes: damping 3.5-7 × 7.03e-5, so 2.5e-4 to 4.9e-4 N m s, with E\_TARGET 1.03 | If new damping × new factor is below 2.5e-4, retrain: new fit as nominal, factor range centred on the new factor, same 5M-step recipe |
| Hand-written energy swing-up | Indirectly: E\_AIM 1.15 was tuned for the old loss | Retune E\_AIM in the sim at the new factor before trying it on the cart |

The swing-up has little margin to absorb the change. On 9 Dec, v3 was caught at 1.43 rad/s against a 1.5 rad/s limit, with only 6 mm left before the 135 mm soft limit. Run the sim checks from the measured\_v3 README (20 randomized swing-ups) with the new model before any real run.

## Checklist

- [ ] Record the current shaft diameter and bearing part number
- [ ] Run the 20° and 150° release tests on the old bearings and keep the logs
- [ ] Decide from the diagnosis table: bearings, end mass, or both
- [ ] Order ZZ bearings with the same bore, thin-section if they fit (buy 4)
- [ ] Degrease and oil the new bearings
- [ ] Swap them, with one bearing locating and one floating
- [ ] Check `enc`, run `zero_pend`, check `THETA_TRIM`
- [ ] Re-fit damping and frictionloss, and find the new large-swing factor
- [ ] Update `pend_hinge` in cartpole.xml
- [ ] Re-run a PID or LQR balance test
- [ ] Check the NN balancer's training range; retrain if outside it
- [ ] Retrain the NN swing-up and retune E\_AIM if the loss dropped
- [ ] Sim-check swing-up (20 trials) before any real run
