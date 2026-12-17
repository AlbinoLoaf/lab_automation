
import time
import matplotlib.pyplot as plt
import numpy as np
from skopt import gp_minimize, load
from skopt.callbacks import CheckpointSaver, VerboseCallback

# Placeholder 18-channel default target matching cli.py (--target nargs=18)
DEFAULT_TARGET = [249, 364, 320, 43, 459, 999, 99, 227, 283, 243, 459, 999, 48, 127, 50, 134, 459, 999]


class Tracker:
    """Tracks the current optimization step."""
    def __init__(self, start_step: int = 0):
        self.step = start_step


class PlotterCallback(VerboseCallback):
    """Logs iteration timing/values and updates a live convergence plot."""

    def __init__(self, n_total: int, tracker: Tracker, n_init: int = 0, n_random: int = 0):
        self.n_init = n_init
        self.n_random = n_random
        self.n_total = n_total
        self.iter_no = 1
        self.tracker = tracker
        self._start_time = time.time()

        self._print_info(start=True)
        self.f, self.ax = plt.subplots(figsize=(7, 7))
        self.ax.set_xlabel("Iteration")
        self.ax.set_ylabel("Mean Squared Error")
        self.ax.set_title("Bayesian Optimization Progress")
        plt.pause(0.1)

    def _plot_info(self, y: float) -> None:
        self.ax.plot(self.iter_no, y, "go")
        self.f.canvas.draw()
        plt.pause(0.1)

    def __call__(self, res) -> None:
        curr_y = res.func_vals[-1]
        curr_min = res.fun
        self.tracker.step = self.iter_no

        time_taken = time.time() - self._start_time
        self._print_info(start=False)
        self._plot_info(y=curr_y)

        print(f"Time taken: {time_taken:.4f} s")
        print(f"Function value obtained: {curr_y:.4f}")
        print(f"Current minimum: {curr_min:.4f}")

        self.iter_no += 1
        if self.iter_no <= self.n_total:
            self._print_info(start=True)
            self._start_time = time.time()


class ColorOptimizer:
    """
    Single-file Bayesian optimizer combining evaluateFitness.py,
    customCallbacks.py, and bayesianOpt.py for RobotController.
    """

    def __init__(
        self,
        controller,
        bounds=None,
        checkpoint_path: str = "./checkpoint.pkl",
        random_state: int = 777,
    ):
        self.controller = controller
        # Default bounds for Pump A and Pump B durations in ms
        self.bounds = bounds if bounds is not None else [(500.0, 5000.0), (500.0, 5000.0)]
        self.checkpoint_path = checkpoint_path
        self.random_state = random_state

        self.tracker = Tracker()
        self.best_fitness = float("inf")
        self.target = list(DEFAULT_TARGET)

    def grow_and_measure(self, individual) -> list:
        """Runs the pumps for the candidate durations and reads the sensor."""
        dur_a = int(round(individual[0]))
        dur_b = int(round(individual[1]))
        print(f"\n[Step {self.tracker.step}] Evaluating durations: Pump A={dur_a} ms, Pump B={dur_b} ms")

        # Run Pump A and Pump B (inward direction, default speed)
        self.controller.run_pump_by_params("a", True, dur_a)
        self.controller.run_pump_by_params("b", True, dur_b)

        # Read the 18-channel spectral sensor
        measure = self.controller.read_sensor()
        return measure

    def evaluate(self, individual) -> float:
        """Calculates the Mean Squared Error (MSE) between target and measured spectrum."""
        measure = self.grow_and_measure(individual)

        if not measure or len(measure) != len(self.target):
            print(f"Warning: Expected {len(self.target)} sensor values, got {len(measure)}. Returning high penalty.")
            return 1e9

        distances = [(self.target[i] - measure[i]) ** 2 for i in range(len(self.target))]
        mse = sum(distances) / len(self.target)

        print(f"Individual: {individual} | MSE: {mse:.4f}")
        if mse < self.best_fitness:
            self.best_fitness = mse

        return mse

    def run(
        self,
        target=None,
        n_calls: int = 10,
        n_initial_points: int = 5,
        resume: bool = False,
        plot: bool = True,
    ):
        """Runs Bayesian optimization using Gaussian Process minimization (LCB)."""
        self.target = list(target) if target is not None else list(DEFAULT_TARGET)
        self.best_fitness = float("inf")
        np.random.seed(self.random_state)

        checkpoint_saver = CheckpointSaver(self.checkpoint_path, compress=9)
        callbacks_list = [checkpoint_saver]

        if resume:
            prev_res = load(self.checkpoint_path)
            done = len(prev_res.x_iters)
            remaining = max(0, n_calls - done)
            self.tracker.step = done

            if plot and remaining > 0:
                callbacks_list.append(PlotterCallback(remaining, self.tracker, n_init=n_initial_points))

            result = gp_minimize(
                self.evaluate,
                self.bounds,
                x0=prev_res.x_iters,
                y0=prev_res.func_vals,
                acq_func="LCB",
                n_calls=remaining,
                n_initial_points=n_initial_points,
                callback=callbacks_list,
                random_state=self.random_state,
            )
        else:
            self.tracker.step = 0
            if plot:
                callbacks_list.append(PlotterCallback(n_calls, self.tracker, n_init=n_initial_points))

            result = gp_minimize(
                self.evaluate,
                self.bounds,
                acq_func="LCB",
                n_calls=n_calls,
                n_initial_points=n_initial_points,
                callback=callbacks_list,
                random_state=self.random_state,
            )

        print("\n=== Optimization Finished ===")
        print(f"Best durations (ms): {result.x}")
        print(f"Best MSE: {result.fun:.4f}")
        return result