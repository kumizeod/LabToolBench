"""Public development manifest. Never use these seeds as a private test set."""
import json
from selection import DEVELOPMENT
from pathlib import Path
rows=[dict(task=k,instance=f'{k}-base',seed=i,mode=m) for k in DEVELOPMENT for i in range(30) for m in ('bare','library','design','expert')]
Path(__file__).with_name('dev.json').write_text(json.dumps(rows,indent=1))
