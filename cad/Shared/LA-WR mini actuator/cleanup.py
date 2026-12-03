"""Close untitled parts/assemblies left open by a failed build run (only ones with no saved path)."""
from swlib import sw
for d in list(sw.GetDocuments or []):
    if not d.GetPathName and d.GetTitle.startswith(("Part", "Assem")):
        print("closing", d.GetTitle); sw.CloseDoc(d.GetTitle)
