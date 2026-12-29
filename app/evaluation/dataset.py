async def evaluate_dataset(
    client,
    provider,
    model,
    prompt,
    items,
    max_output_tokens,
):
    results = []
    for item in items:
        response = await client.post(
            "/generate",
            params={"provider": provider},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": item["text"]},
                ],
                "max_output_tokens": max_output_tokens,
            },
        )
        if response.is_error:
            detail = getattr(response, "text", "")
            raise RuntimeError(
                f"Оценка {item['id']} через {provider} завершилась "
                f"с кодом {response.status_code}: {detail}"
            )

        result = response.json()
        prediction = result["text"].strip().lower()
        results.append(
            {
                "id": item["id"],
                "expected": item["expected"],
                "prediction": prediction,
                "correct": prediction == item["expected"],
                "actual_model": result["model"],
                "usage": result["usage"],
            }
        )
    return results
