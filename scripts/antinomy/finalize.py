"""ant-draft.md -> ant-final.md: the Antinomy's passage for hand.md, with the marks and notes settled on the scan."""
import re
from pathlib import Path
HERE = Path(__file__).parent
K = Path("/Users/daniel/Projects/Anamnesis Editions/Kant - Critique of Pure Reason (1929)")
vocab = set(re.findall(r"[a-z]+", (K / "proofreading/reconciled.md").read_text().lower()))
dict_words = {w.strip().lower() for w in open("/usr/share/dict/words")}
s = (HERE / "ant-draft.md").read_text()
s = "\n".join(l for l in s.splitlines() if not l.startswith("%"))

def hy(m):
    w = (m.group(1) + m.group(3)).lower()
    if w in vocab or w in dict_words:
        return f"{m.group(1)}{m.group(3)} {{page {m.group(2)}}}"
    return f"{m.group(1)}-{m.group(3)} {{page {m.group(2)}}}"
s = re.sub(r"(\w+)- \{page (\d+)\}\s+(\w+)", hy, s)
s = re.sub(r"\{page (\d+)\}\s+", r"{page \1} ", s)

PATCHES = [
    ('intuition" as within certain limits, can be 8... se  iteuc ls ⟦A 428⟧⟦B 456⟧thought',
     "intuition{^a} as within certain limits, can be ⟦A 428⟧⟦B 456⟧thought"),
    ('unit to unit." In order', "unit to unit.{^a} In order"),
    ('of extension."', "of extension.{^b}"),
    ('full or empty," may', "full or empty,{^a} may"),
    ("non-entities, ' empty", "non-entities,{^1} empty"),
    ('never be completed." Hence', "never be completed.{^a} Hence"),
    ("explanation' of the", "explanation{^1} of the"),
    ("atomus.' As I", "atomus.{^1} As I"),
    ("the thesis! of", "the thesis{^1} of"),
    ("fills this space! Were", "fills this space! Were"),
    ("representation, ' I ') anything", "representation, ‘I’) anything"),
    ("a relative! and never", "a relative{^1} and never"),
    ("given us.* But", "given us.{^a} But"),
    ("no single member? of it", "no single member{^2} of it"),
    ('their series." Now this', "their series.{^a} Now this"),
    ("or a thing' distinct", "or a thing{^1} distinct"),
    ('M. de Mairan" régarded', "M. de Mairan{^1} regarded"),
    ("saltus (perdBaot eis ado yévos)", "*saltus* (μετάβασις εἰς ἄλλο γένος)"),
    ("con-posite", "composite"),
    ("Asregards thesecond", "As regards the second"), ("Spaceis", "Space is"), ("totalityin", "totality in"),
    ("existenceofthings", "existence of things"), ("compositethe latter", "composite—the latter"),
    ("(mole-culae)", "(*moleculae*)"), ("mereaggregation", "mere aggregation"),
    ("pseudo-rationalassertionsthat", "pseudo-rational assertions that"), ("notin the", "not in the"),
    ("seek-ingsomething", "seeking something"),
]
for a, b in PATCHES:
    n = s.count(a)
    if n != 1:
        print("PATCH", n, a)
    s = s.replace(a, b)
# the series of a necessary being, 443: "since the existence of a series¹ cannot be necessary"
s, n = re.subn(r"since the existence of a series(?:\s?[1'’\"*])? cannot", "since the existence of a series{^1} cannot", s)
print("series", n)
NOTES = {
    "First Conflict": [
        "[a] An indeterminate quantum can be intuited as a whole when it is such that though enclosed within limits we do not require to construct its totality through measurement, that is, through the successive synthesis of its parts. For the limits, in cutting off anything further, themselves determine its completeness.",
        "[a] The concept of totality is in this case simply the representation of the completed synthesis of its parts; for, since we cannot obtain the concept from the intuition of the whole—that being in this case impossible—we can apprehend it only through the synthesis of the parts viewed as carried, at least in idea, to the completion of the infinite.",
        "[b] Space is merely the form of outer intuition (formal intuition). It is not a real object which can be outwardly intuited. Space, as prior to all things which determine (occupy or limit) it, or rather which give an empirical intuition in accordance with its form, is, under the name of absolute space, nothing but the mere possibility of outer appearances in so far as they either exist in themselves or can be added to given appearances. Empirical intuition is not, therefore, a composite of appearances and space (of perception and empty intuition). The one is not the correlate of the other in a synthesis; they are connected in one and the same empirical intuition as matter and form of the intuition. If we attempt to set one of these two factors outside the other, space outside all appearances, there arise all sorts of empty determinations of outer intuition, which yet are not possible perceptions. For example, a determination of the relation of the motion (or rest) of the world to infinite empty space is a determination which can never be perceived, and is therefore the predicate of a mere thought-entity."],
    "Observation on the First": [
        "[a] This quantum therefore contains a quantity (of given units) which is greater than any number—which is the mathematical concept of the infinite.",
        "[a] It will be evident that what we here desire to say is that empty space, so far as it is *limited by appearances*, that is, empty space *within the world*, is at least not contradictory of transcendental principles and may therefore, so far as they are concerned, be admitted. This does not, however, amount to an assertion of its possibility.",
        "[1] [*Undinge*.]"],
    "Second Conflict": ["[1] [*Exposition*.]"],
    "Observation on the Second": [
        "[1] [*den Atomus*. This use of the term as a masculine is peculiar to Kant.]",
        "[1] [Reading, with Mellin and Valentiner, *These* for *Antithese*.]"],
    "Third Conflict": ["[1] [*subalternen*.]"],
    "Fourth Conflict": [
        "[a] Time, as the formal condition of the possibility of changes, is indeed objectively prior to them; subjectively, however, in actual consciousness, the representation of time, like every other, is given only in connection with perceptions.",
        "[1] [*Menge*.]",
        "[2] [*Teil*.]",
        "[a] The word ‘begin’ is taken in two senses; first as *active*, signifying that as cause it begins (*infit*) a series of states which is its effect; secondly as *passive*, signifying the causality which begins to operate (*fit*) in the cause itself. I reason here from the former to the latter meaning."],
    "Observation on the Fourth": ["[1] [*ein Ding*.]", "[1] [J. J. D. de Mairan (1678–1771).]"],
}
blocks = re.split(r"\n(?=####### )", s)
for i, b in enumerate(blocks):
    for k, ns in NOTES.items():
        if b.startswith("####### " + k):
            blocks[i] = b.rstrip("\n") + "\n" + "\n".join(ns)
s = "\n".join(blocks)
marks = re.findall(r"\{\^(\w)\}", s)
notes_ = re.findall(r"^\[(\w)\] ", s, re.M)
print("marks", "".join(marks)); print("notes", "".join(notes_))
s = re.sub(r"^####### (\w+ Conflict)", r"####### ~The Antinomy of Pure Reason | \1", s, flags=re.M)
head, rest = s.split("<!-- Page 424 -->", 1)
assert head.strip() == "####### ~The Antinomy of Pure Reason | First Conflict of the Transcendental Ideas", head
i = rest.index("{minor} Proof", rest.index("{minor} Proof") + 5)
rest = rest[:i] + "{minor} ⟦A 427⟧⟦B 455⟧Antithesis\nThe world has no beginning, and no limits in space; it is infinite as regards both time and space.\n" + rest[i:]
s = (head.strip() + "\n{minor} ⟦A 426⟧⟦B 454⟧Thesis\nThe world has a beginning in time, and is also limited as regards space.\n"
     "[a] The antinomies follow one another in the order of the transcendental ideas above enumerated [p. 390].\n"
     "<!-- Page 424 -->" + rest)
s = re.sub(r"\n{2,}", "\n", s)
(HERE / "ant-final.md").write_text("% The Antinomy's four conflicts and their observations, set in two columns on PDF 424-448 (pp. 397-421): "
    "each column in turn, rebuilt from the hOCR's line boxes, each line voted among the readings (scratch antinomy.py)\n" + s.strip() + "\n")
