import os
from pathlib import Path

from pydantic import BaseModel, model_validator


class FastCoreConfig(BaseModel):
    url: str

    base_dir: Path = Path(__file__).resolve().parents[2]
    static_path: Path = base_dir / "static"
    templates_path: Path = base_dir / "templates"
    tmp_path: Path = Path("/tmp")
    root_path: str
    secretkey: str
    ssh_port: int

    @model_validator(mode="after")
    def create_tmp_path(self):
        os.makedirs(self.tmp_path, exist_ok=True)
        os.makedirs(self.templates_path, exist_ok=True)
        os.makedirs(self.static_path, exist_ok=True)
        return self
