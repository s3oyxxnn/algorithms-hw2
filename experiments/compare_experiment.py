import csv
import random
import sys
from pathlib import Path

if __package__ in (None, ""):
    project_root = str(Path(__file__).resolve().parent.parent)
    if project_root not in sys.path:
        sys.path.insert(0, project_root)

from src.hash_table import HashTable
from src.linear_probing import LinearProbingTable


CAPACITY = 4093
DEFAULT_LOAD_FACTORS = tuple(index / 10 for index in range(1, 10))
DEFAULT_TRIALS = 10000
DEFAULT_SEED = 42
KEY_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
RESULTS_PATH = Path("experiments/compare_results.csv")
SVG_PATH = Path("experiments/compare_results.svg")


def theoretical_cost(load_factor):
    return (
        1 + load_factor / 2,
        load_factor,
        (1 + 1 / (1 - load_factor)) / 2,
        (1 + 1 / (1 - load_factor) ** 2) / 2,
    )


def _count_chaining_nodes(table, key, successful):
    index = table.bucket_index(key)
    comparisons = 0

    for stored_key in table.bucket(index):
        comparisons += 1
        if stored_key == key:
            if not successful:
                raise RuntimeError(f"Unsuccessful key was found: {key}")
            return comparisons

    if successful:
        raise RuntimeError(f"Inserted key was not found: {key}")
    return comparisons


def _write_results_csv(results, output_path):
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(
            (
                "load_factor",
                "chaining_success_experimental",
                "chaining_success_theoretical",
                "chaining_failure_experimental",
                "chaining_failure_theoretical",
                "linear_success_experimental",
                "linear_success_theoretical",
                "linear_failure_experimental",
                "linear_failure_theoretical",
            )
        )
        writer.writerows(results)


def run_experiment(
    load_factors=DEFAULT_LOAD_FACTORS,
    trials=DEFAULT_TRIALS,
    seed=DEFAULT_SEED,
):
    load_factors = tuple(load_factors)
    if not load_factors:
        raise ValueError("load_factors must not be empty")
    if not isinstance(trials, int) or trials <= 0:
        raise ValueError("trials must be a positive integer")
    if any(
        not isinstance(load_factor, (int, float))
        or not 0 < load_factor < 1
        for load_factor in load_factors
    ):
        raise ValueError("load factors must be greater than 0 and less than 1")

    query_generator = random.Random(seed)
    key_generator = random.Random(2026)
    results = []

    for load_factor in load_factors:
        item_count = round(load_factor * CAPACITY)
        if item_count < 1:
            raise ValueError("load factor must produce at least one key")

        chaining_table = HashTable(capacity=CAPACITY, max_load=None)
        linear_table = LinearProbingTable(capacity=CAPACITY, max_load=None)
        labels = [
            "".join(key_generator.choices(KEY_ALPHABET, k=12))
            for _ in range(item_count)
        ]
        hit_keys = [f"https://{label}.com" for label in labels]
        miss_keys = [f"https://{label}.net" for label in labels]

        for key in hit_keys:
            chaining_table[key] = True
            linear_table[key] = True

        chaining_success = 0
        chaining_failure = 0
        linear_success = 0
        linear_failure = 0
        for _ in range(trials):
            query_index = query_generator.randrange(item_count)
            hit_key = hit_keys[query_index]
            chaining_success += _count_chaining_nodes(
                chaining_table,
                hit_key,
                successful=True,
            )
            linear_success += len(linear_table.probe_sequence(hit_key))

            query_index = query_generator.randrange(item_count)
            miss_key = miss_keys[query_index]
            chaining_failure += _count_chaining_nodes(
                chaining_table,
                miss_key,
                successful=False,
            )
            linear_failure += len(linear_table.probe_sequence(miss_key))

        (
            chaining_success_theory,
            chaining_failure_theory,
            linear_success_theory,
            linear_failure_theory,
        ) = theoretical_cost(load_factor)
        results.append(
            (
                load_factor,
                chaining_success / trials,
                chaining_success_theory,
                chaining_failure / trials,
                chaining_failure_theory,
                linear_success / trials,
                linear_success_theory,
                linear_failure / trials,
                linear_failure_theory,
            )
        )

    _write_results_csv(results, RESULTS_PATH)
    write_svg(results, SVG_PATH)
    _print_results(results)
    return results


def _print_results(results):
    print(
        "α | 체이닝 성공(실험/이론) | 체이닝 실패(실험/이론) | "
        "선형 성공(실험/이론) | 선형 실패(실험/이론)"
    )
    for row in results:
        print(
            f"{row[0]:.1f} | {row[1]:.3f}/{row[2]:.3f} | "
            f"{row[3]:.3f}/{row[4]:.3f} | "
            f"{row[5]:.3f}/{row[6]:.3f} | "
            f"{row[7]:.3f}/{row[8]:.3f}"
        )


def write_svg(results, output_path):
    results = tuple(results)
    if not results:
        raise ValueError("results must not be empty")

    width = 1000
    height = 560
    margin_left = 80
    margin_right = 270
    margin_top = 45
    margin_bottom = 70
    plot_width = width - margin_left - margin_right
    plot_height = height - margin_top - margin_bottom

    load_factors = [row[0] for row in results]
    minimum_load = min(load_factors)
    maximum_load = max(load_factors)
    if minimum_load == maximum_load:
        maximum_load = minimum_load + 1

    maximum_cost = max(
        max(row[1], row[2], row[3], row[4], row[5], row[6], row[7], row[8])
        for row in results
    )
    maximum_cost = max(1, maximum_cost * 1.1)

    def x_position(load_factor):
        return margin_left + (
            (load_factor - minimum_load) / (maximum_load - minimum_load)
        ) * plot_width

    def y_position(cost):
        return margin_top + plot_height - (cost / maximum_cost) * plot_height

    series = (
        ("체이닝 성공 실험", 1, "#1f77b4", False, True),
        ("체이닝 성공 이론", 2, "#1f77b4", True, False),
        ("체이닝 실패 실험", 3, "#d62728", False, True),
        ("체이닝 실패 이론", 4, "#d62728", True, False),
        ("선형 성공 실험", 5, "#2ca02c", False, True),
        ("선형 성공 이론", 6, "#2ca02c", True, False),
        ("선형 실패 실험", 7, "#9467bd", False, True),
        ("선형 실패 이론", 8, "#9467bd", True, False),
    )
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
        f'height="{height}" viewBox="0 0 {width} {height}">',
        "<title>체이닝과 선형 탐지 해시 테이블 비교</title>",
        '<rect width="100%" height="100%" fill="white"/>',
        (
            f'<text x="{margin_left + plot_width / 2:g}" y="25" '
            'text-anchor="middle" font-family="sans-serif" font-size="16">'
            "체이닝과 선형 탐지 해시 테이블 비교</text>"
        ),
    ]

    for tick in range(6):
        cost = maximum_cost * tick / 5
        y = y_position(cost)
        elements.append(
            f'<line x1="{margin_left}" y1="{y:.2f}" '
            f'x2="{margin_left + plot_width}" y2="{y:.2f}" '
            'stroke="#dddddd"/>'
        )
        elements.append(
            f'<text x="{margin_left - 10}" y="{y + 4:.2f}" '
            'text-anchor="end" font-family="sans-serif" font-size="11">'
            f"{cost:.1f}</text>"
        )

    elements.extend(
        (
            f'<line x1="{margin_left}" y1="{margin_top}" '
            f'x2="{margin_left}" y2="{height - margin_bottom}" '
            'stroke="black"/>',
            f'<line x1="{margin_left}" y1="{height - margin_bottom}" '
            f'x2="{margin_left + plot_width}" y2="{height - margin_bottom}" '
            'stroke="black"/>',
            (
                f'<text x="{margin_left + plot_width / 2:g}" '
                f'y="{height - 18}" text-anchor="middle" '
                'font-family="sans-serif" font-size="13">적재율 α</text>'
            ),
            (
                f'<text x="20" y="{margin_top + plot_height / 2:g}" '
                f'transform="rotate(-90 20 {margin_top + plot_height / 2:g})" '
                'text-anchor="middle" font-family="sans-serif" '
                'font-size="13">평균 비교 수</text>'
            ),
        )
    )

    for load_factor in load_factors:
        x = x_position(load_factor)
        elements.append(
            f'<line x1="{x:.2f}" y1="{height - margin_bottom}" '
            f'x2="{x:.2f}" y2="{height - margin_bottom + 5}" '
            'stroke="black"/>'
        )
        elements.append(
            f'<text x="{x:.2f}" y="{height - margin_bottom + 20}" '
            'text-anchor="middle" font-family="sans-serif" font-size="11">'
            f"{load_factor:.1f}</text>"
        )

    for label, column, color, dashed, show_points in series:
        points = " ".join(
            f"{x_position(row[0]):.2f},{y_position(row[column]):.2f}"
            for row in results
        )
        dash_attribute = ' stroke-dasharray="7 5"' if dashed else ""
        elements.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            f'stroke-width="2"{dash_attribute}/>'
        )
        if show_points:
            for row in results:
                elements.append(
                    f'<circle cx="{x_position(row[0]):.2f}" '
                    f'cy="{y_position(row[column]):.2f}" r="3.5" '
                    f'fill="{color}"/>'
                )

    legend_x = margin_left + plot_width + 25
    legend_y = margin_top + 8
    for index, (label, _, color, dashed, show_points) in enumerate(series):
        y = legend_y + index * 24
        dash_attribute = ' stroke-dasharray="7 5"' if dashed else ""
        elements.append(
            f'<line x1="{legend_x}" y1="{y}" x2="{legend_x + 25}" y2="{y}" '
            f'stroke="{color}" stroke-width="2"{dash_attribute}/>'
        )
        if show_points:
            elements.append(
                f'<circle cx="{legend_x + 12.5}" cy="{y}" r="3.5" '
                f'fill="{color}"/>'
            )
        elements.append(
            f'<text x="{legend_x + 32}" y="{y + 4}" '
            'font-family="sans-serif" font-size="11">'
            f"{label}</text>"
        )

    elements.append("</svg>")
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(elements), encoding="utf-8")


def main():
    run_experiment()


if __name__ == "__main__":
    main()
