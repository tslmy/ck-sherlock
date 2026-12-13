from game.simulate import run_experiments
from kernel.engine import plotter


def simulate_experiments_and_plot(
    data: dict,
    puzzle_definition: dict,
    temperature: float,
    diag: bool = False,
) -> tuple[str, str, float]:
    """Simulate the puzzle and draw the plots as SVG for the Flask app."""
    true_data, user_data, score = run_experiments(
        data, puzzle_definition, temperature, diag=diag
    )
    plot_individual, plot_combined = plotter.sub_plots(
        job_id=data["jobID"],
        plotting_dict=puzzle_definition["coefficient_dict"],
        true_data=true_data,
        user_data=user_data,
    )
    return plot_combined, plot_individual, score
