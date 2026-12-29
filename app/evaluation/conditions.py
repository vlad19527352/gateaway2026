CONDITION_FIELDS = (
    "code_version",
    "prompt_version",
    "dataset_version",
    "dataset_split",
    "pricing_version",
    "parameters",
    "environment",
)


def different_experiment_conditions(left, right):
    left_experiment = left["experiment"]
    right_experiment = right["experiment"]
    return [
        field
        for field in CONDITION_FIELDS
        if left_experiment[field] != right_experiment[field]
    ]
