"""Side-by-side comparison and editable draft from the native house recorder."""


def draw(cat):
    states = cat.pages["Residences"]["states"]
    for size, name in enumerate(("Standard", "Compact")):
        cat.scene("Buildings", "House food", name, "Merchant house", artwork=True)
        for label, suffix in (("Overview", "Locked"), ("Missing fruit", "Locked · Food details"),
                              ("Ready", "Ready · Food details")):
            state = next(s for s in states if s["name"] == "Merchant house · " + suffix)
            cat.state["views"].append(dict(state["views"][size], name=label))
        cat.state["note"] = (
            "The original plate shows hunger coverage. Each segment counts one food. "
            "Gold outlines show alternatives for missing groups."
        )


def editor(page, assets):
    """Build a portable draft using the recorded controls for both UI sizes."""
    import json
    from pathlib import Path

    used = set()
    states = []
    for state in page["states"]:
        sizes = []
        detail = state["name"].endswith(" · Food details")
        for view in state["views"]:
            layers = []
            last = None
            boxes = {(x, y): label for label, x, y, *_ in view["boxes"]}
            for key, x, y, w, h in view["layers"]:
                used.add(key)
                top = round(y * 245 / view["w"])
                group = ""
                if "/THUMBNAILDIVERSES/" in key:
                    group = "Upgrade button"
                elif "/PLUS_HUNGER/" in key:
                    group = "Hunger"
                elif "/PLUS_MATERIAL/" in key or "/PLUS_COST/" in key or "/PLUS_MASONRY/" in key:
                    group = "Upgrade costs"
                elif "/PLUS_GROUP/" in key:
                    group = boxes[x, y]
                elif "/SLIDER_" in key or "/PLUS_VARIETY/" in key:
                    group = "Food row"
                elif "/VIEWINFOSCHIFFMAIN_SEPERATOR/" in key:
                    group = "Cost divider" if top > 500 else "Service divider"
                elif "/satisfaction/" in key:
                    group = last
                elif "/WARENICONS_" in key:
                    group = "Upgrade costs" if top > 590 else boxes[x, y]
                elif key.startswith("stand/") and top > 500:
                    group = "Upgrade costs" if top > 590 else "Food row"
                last = group
                layers.append([key, group, x, y, w, h])
            sizes.append(layers)
        rank, example, *_ = state["name"].split(" · ")
        states.append(dict(rank=rank, example=example, detail=detail, sizes=sizes))
    data = json.dumps(
        dict(states=states, assets={k: assets[k] for k in sorted(used)}),
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    return (
        Path(__file__)
        .with_name("house_editor.html")
        .read_text()
        .replace("{{data}}", data)
    )
