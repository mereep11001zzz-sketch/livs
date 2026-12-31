from pathlib import Path
import hashlib,json,numpy as np
p=Path(__file__).resolve().parent
old=(p/'patch/reconstruct-original.py').read_text()
source=old.replace("pathlib.Path('w121-recovered/patch')","pathlib.Path(__file__).resolve().parent/'patch'").replace("pathlib.Path('w121-recovered/terrain-base')","pathlib.Path(__file__).resolve().parent/'terrain-base'")
exec(compile(source,'pinned-reconstruct','exec'),{'__file__':__file__})
