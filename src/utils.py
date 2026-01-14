def buildup_color(buildup_type):
    return {
        "Long Buildup": "#d4edda",
        "Short Buildup": "#f8d7da",
        "Long Unwinding": "#fff3cd",
        "Short Covering": "#cce5ff",
        "Price Only": "#eeeeee",
    }.get(buildup_type, "")
