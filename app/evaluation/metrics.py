from statistics import mean


def build_metrics_report(observations, pricing):
    grouped = {}
    for observation in observations:
        grouped.setdefault(observation["model"], []).append(observation)

    runs = {}
    for model, items in grouped.items():
        rates = pricing["models"][model]
        total_items = len(items)
        correct_items = sum(1 for item in items if item["correct"])
        total_input_tokens = sum(
            item["usage"]["input_tokens"] for item in items
        )
        total_output_tokens = sum(
            item["usage"]["output_tokens"] for item in items
        )
        estimated_cost = (
            total_input_tokens * rates["input_per_million"]
            + total_output_tokens * rates["output_per_million"]
        ) / 1_000_000

        runs[model] = {
            "total_items": total_items,
            "correct_items": correct_items,
            "accuracy": round(correct_items / total_items, 4),
            "average_latency_ms": round(
                mean(item["latency_ms"] for item in items),
                2,
            ),
            "total_input_tokens": total_input_tokens,
            "total_output_tokens": total_output_tokens,
            "estimated_cost": round(estimated_cost, 6),
        }

    return {
        "pricing_version": pricing["version"],
        "runs": runs,
    }
