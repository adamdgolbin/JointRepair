# JointRepair for FreeCAD

**The problem:** you add a fillet, a pocket or a hole to a part, or re-import a STEP file, and the assembly falls apart. Parts jump to odd places, or a joint shows **"Broken link"**. Editing a part can renumber its faces and edges, so a joint that pointed at "Face6" now points at a different face, or at one that no longer exists. Re-picking every joint by hand takes a long time.

**What JointRepair does:**

- **SNAPSHOT:** run it once before a risky edit. It stores, inside the document, exactly what every joint points at: the plane, the axis and radius, the point.
- **REPAIR:** run it after the edit. It finds the same face, edge or vertex again on the edited part and re-attaches the joint to it. The joint keeps its type, name, offsets and limits. Then it solves the assembly and puts the parts back where they were.
- **DIAGNOSE:** changes nothing. It lists every joint and says whether its references still match.

When it can't prove a match is right, JointRepair leaves that joint alone and tells you why. It does this when a hole has moved, when there are two equally good candidates, or when the solver rejects the repaired joints. It never guesses.

By [Moment Arm Tools](https://momentarmtools.com) · Built with AI assistance · MIT license, provided as is, without warranty.

---

## Requirements
FreeCAD 1.0 or newer with the built-in Assembly workbench. Tested on FreeCAD 1.1.3 on Windows. Nothing else to install.

## Install
Copy `JointRepair.FCMacro` **and** `jointrepair_core.py` into your FreeCAD macro folder. **Macro > Macros…** shows the path.

## Use
1. Open the assembly while every joint is still correct. Run **Macro > Macros… > JointRepair.FCMacro > Execute** and choose **Snapshot**. Save the file; the snapshot is saved with it.
2. Edit your parts: add features, change sizes, re-import a STEP file.
3. Run JointRepair again and choose **Repair**. Read the summary. Details go to `JointRepair_Report.txt` next to the file.

Don't like the result? **Edit > Undo** reverses the whole repair in one step.

After a repair where every joint is healthy, the snapshot is refreshed automatically. Your next edit is then covered too.

## What it can repair
| Situation | With a snapshot | Without one |
|---|---|---|
| Faces/edges renumbered by an edit (joint points at the wrong face, parts jump) | **Yes** | No: a wrong-but-existing face can't be recognised without knowing what it was |
| Joint shows "Broken link" (the face/edge number no longer exists) | **Yes** | **Yes**, by finding the element that sits exactly where the joint was |
| The face got bigger or smaller (e.g. a notch cut into it), so the joint point moved | **Yes**: the joint offset is adjusted so the joint stays put | No |
| A part was deleted and re-imported under the same name | **Yes**: joints move to the new part, which is placed where the old one was | No |
| The geometry really moved (the hole is now 5 mm further along) | Left alone and reported. Re-pick that joint by hand | Left alone |
| Several equally good matches | Left alone and listed | Left alone |

## Settings (top of the macro)
| Setting | Default | Meaning |
|---|---|---|
| `mode` | ask | `ask` shows the dialog; or always `snapshot`, `repair` or `diagnose` |
| `lin_tol_mm` / `ang_tol_deg` | 0.001 / 0.01 | How exact "the same place" and "the same direction" are |
| `keep_joint_frame` | True | If a face changed size, adjust the joint offset so the joint stays where it was |
| `find_replaced_parts` | True | Joints of a deleted part go to a new part with the same name |
| `place_replaced_parts` | True | Put that new part where the old one was before solving |
| `restore_positions` | True | Before solving, put parts back where they were at the snapshot. This undoes the jump the broken joints caused. Parts added after the snapshot are not touched |
| `snapshot_after_repair` | True | Refresh the snapshot when every joint is healthy after a repair |

## Limits (please read)
- Works on Assembly-workbench joints. It repairs what the joint points at, not the joint type or values. Tested with Fixed and Revolute joints on faces, edges and vertices. The other joint types store their references the same way, but they are not tested yet.
- Only geometry that is still there can be found again. If you moved or resized the hole a pin sits in, the repair stops there, and you re-pick that joint.
- Nested sub-assemblies: run it in each assembly document.
- The FreeCAD Assembly workbench is young, and its scripting may change between versions. Tested versions are listed above.
- Always keep a copy of important files before large edits.

## Support and custom work
Report bugs under **Issues** (please attach a small example file if you can). For setup help or a custom CAD macro (paid work), see [custom macros](https://momentarmtools.com/b/custom-cad-macro-development) or email momentarmtools@gmail.com.

---
*FreeCAD belongs to its respective owners. Moment Arm Tools is not affiliated with it.*
