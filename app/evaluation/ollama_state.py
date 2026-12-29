async def get_model_state(client, model):
    tags_response = await client.get("/api/tags")
    tags = tags_response.json()
    downloaded = {item["name"] for item in tags["models"]}
    if model not in downloaded:
        return "not_downloaded"

    ps_response = await client.get("/api/ps")
    ps = ps_response.json()
    in_memory = {item["name"] for item in ps["models"]}
    if model in in_memory:
        return "in_memory"

    return "on_disk"
