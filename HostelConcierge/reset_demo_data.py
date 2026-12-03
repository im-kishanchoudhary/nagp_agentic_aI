"""Restores data/ from data_seed/ so every demo take starts from the same guests, menu and orders."""
import shutil

import config

shutil.copytree(config.ROOT / "data_seed", config.DATA_DIR, dirs_exist_ok=True)
print(f"Reset {config.DATA_DIR} from data_seed/")
