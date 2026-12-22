# Course handouts

The handouts that go with the PDF guides, each as a PDF (with its diagrams) and as Markdown
(text and tables, easy to diff; diagrams are left out). They were written as Claude Docs. The
doc is the copy you edit: after a change, export it again (PDF and Markdown) and replace
the files here.

| Handout | Goes with | Files | Doc |
|---|---|---|---|
| Monitoring the cart-pole from Matlab | step 8 onward | [PDF](matlab_monitoring.pdf), [Markdown](matlab_monitoring.md) | [doc](https://claude.ai/artifact/KHPgQXbJkuBxiJuY7ekTM9) |
| Updating the pendulum bearings | steps 8 and 10 | [PDF](pendulum_bearings.pdf), [Markdown](pendulum_bearings.md) | [doc](https://claude.ai/artifact/3N2qN4y6jB1fKU9mpToz6h) |
| LQR for the Cartpole: From Theory to Gains | step 11 | [PDF](lqr_theory_to_gains.pdf), [Markdown](lqr_theory_to_gains.md) | [doc](https://claude.ai/artifact/6atZSKuwW8mMYcmawGFVvY) |
| Cart-pole RL training setup, and adapting it to a walking hexapod | steps 12 and 13 | [PDF](rl_training_setup_hexapod.pdf), [Markdown](rl_training_setup_hexapod.md) | [doc](https://claude.ai/artifact/9tMLRQ9S1eWLGdnbUDWyCx) |
| How the cart-pole RL training evolved | steps 12 to 14 | [PDF](rl_training_history.pdf), [Markdown](rl_training_history.md) | [doc](https://claude.ai/artifact/93QGifaDBFMMQdfUTJbsot) |
| Closing the cart-pole sim-to-real gap | step 13 | [PDF](sim_to_real_gap.pdf), [Markdown](sim_to_real_gap.md) | [doc](https://claude.ai/artifact/UhVosHvQVxHTSM6NjrmTsN) |
| Measuring a moving base | step 8 onward | PDF not exported yet, [Markdown](base_imu.md) | no doc yet: edit the Markdown |
| Residual RL for the Cartpole: Teaching a Correction on Real Data | step 13 | [PDF](residual_rl.pdf), [Markdown](residual_rl.md) | [doc](https://claude.ai/artifact/Xj1WzW4mmsszMMVMYPaV9X) |

The pole-location handout ("How the pendulum rebuild moves the poles") lives with its scripts in
`analysis/pole_locations/README.md`.

Exported 17 Dec 2026.

Equations use GitHub's ```math blocks, so they render as formatted math on github.com. The export from the doc writes ```latex: change those to ```math after re-exporting.
