from app import config


def object_top_z(position: tuple[float, float, float], size: tuple[float, float, float]) -> float:
    return position[2] + size[2] / 2


def table_place_z(size: tuple[float, float, float]) -> float:
    return config.TABLE_Z + size[2] / 2 + config.PLACE_MARGIN


def is_inside_table(position: tuple[float, float, float]) -> bool:
    x, y, _ = position
    return config.TABLE_X_MIN <= x <= config.TABLE_X_MAX and config.TABLE_Y_MIN <= y <= config.TABLE_Y_MAX


def is_pose_reachable(position: tuple[float, float, float]) -> bool:
    x, y, z = position
    return (
        config.REACH_X_MIN <= x <= config.REACH_X_MAX
        and config.REACH_Y_MIN <= y <= config.REACH_Y_MAX
        and config.REACH_Z_MIN <= z <= config.REACH_Z_MAX
    )


def clamp_to_table(x: float, y: float) -> tuple[float, float]:
    return (
        min(max(x, config.TABLE_X_MIN), config.TABLE_X_MAX),
        min(max(y, config.TABLE_Y_MIN), config.TABLE_Y_MAX),
    )

