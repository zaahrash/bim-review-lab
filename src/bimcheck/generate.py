"""Generate two original, synthetic IFC4 models, with stable GlobalIds."""
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
import numpy as np

ROWS = [
    # mark; grid ref; zone; reference x (mm); actual X, rev A (mm)
    ("C01", "A", "office", 0, 3),
    ("C02", "B", "office", 2000, 2018),
    ("C03", "C", "service", 4000, 4014),
    ("C04", "D", "pilot", 6000, 6000),
    ("C05", "E", "atrium", 8000, 8008),
    ("C06", "F", "office", 10000, 10022),
]


def create_models(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for rev in ("A", "B"):
        f = ifcopenshell.api.run("project.create_file", version="IFC4")
        root = lambda c, n: ifcopenshell.api.run("root.create_entity", f, ifc_class=c, name=n)
        project = root("IfcProject", "Synthetic educational building")
        site, building, storey = root("IfcSite", "Demo site"), root("IfcBuilding", "Demo building"), root("IfcBuildingStorey", "Level 0")
        for parent, child in ((project, site), (site, building), (building, storey)):
            ifcopenshell.api.run("aggregate.assign_object", f, products=[child], relating_object=parent)
        ifcopenshell.api.run("unit.assign_unit", f)  # millimetres for length
        model_ctx = ifcopenshell.api.run("context.add_context", f, context_type="Model")
        body = ifcopenshell.api.run("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model_ctx)
        for mark, grid, zone, _, original_x in ROWS:
            x = 2004 if mark == "C02" and rev == "B" else original_x
            column = root("IfcColumn", mark)
            column.GlobalId = ifcopenshell.guid.compress(uuid5(NAMESPACE_URL, f"synthetic-bim-review:{mark}").hex)
            column.Tag = mark
            ifcopenshell.api.run("spatial.assign_container", f, products=[column], relating_structure=storey)
            profile = f.create_entity("IfcRectangleProfileDef", ProfileType="AREA", ProfileName="300x300", XDim=300.0, YDim=300.0)
            rep = ifcopenshell.api.run("geometry.add_profile_representation", f, context=body, profile=profile, depth=3.0, cardinal_point=5)
            ifcopenshell.api.run("geometry.assign_representation", f, product=column, representation=rep)
            matrix = np.identity(4)
            matrix[0, 3] = x / 1000  # API accepts metres in SI mode
            ifcopenshell.api.run("geometry.edit_object_placement", f, product=column, matrix=matrix, is_si=True)
            pset = ifcopenshell.api.run("pset.add_pset", f, product=column, name="Pset_DemoValidation")
            ifcopenshell.api.run("pset.edit_pset", f, pset=pset, properties={"GridRef": grid, "Zone": zone})
        f.write(str(folder / f"model_{rev.lower()}.ifc"))


if __name__ == "__main__":
    create_models(Path("data/models"))
