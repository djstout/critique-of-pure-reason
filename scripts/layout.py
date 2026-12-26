"""Lay out the settled text: headings, paragraphs, small type, verse and each page's notes.

Every line of proofreading/reconciled.md (with the corrections of scripts/proofreading.py, via scripts/text.py) has the
box and type size of the printed line it came from (proofreading/geometry.tsv, written by scripts/reconcile.py).

The book sets its body at a line pitch of about 62 pixels, its quotations, verse and notes in a smaller type at about
50–55. The readings' type size is noisy (a body line can read anywhere from 43 to 52), so the pitch decides, with the
size only to break ties. So, page by page:

  headings    from STRUCTURE (below): every heading, subtitle, epigraph and signature, each checked on the scan
  notes       the run of small type at the foot of the page, from the first of its lines that begins with a figure
  small       small type within the text: a quotation, or verse (a run whose lines are set in and mostly stop short)
  paragraphs  begin where a line is set in from the left edge (fitted per page: the scan is skewed), or after a line
              that ends a sentence well short of the right edge
  marks       the printer's gathering marks at the foot of a page (B, C2…) are dropped

Some passages the readings could not follow (the numbered verses of the Gita, the list of essays in Appendix XII) are
set by hand from the scan in proofreading/hand.md and stand in for those lines.

Lines are joined into paragraphs; a word broken at a line end is joined, keeping the hyphen only if the book never
prints the word unbroken. A paragraph that runs on from the page before starts with "+ ".

Output: proofreading/text.md (one block to a line, `<!-- Page N -->` between pages):

  # Foreword by the Author                    a piece of the front matter
  ## Chapter I: The Rational and …            a chapter (## Appendix I: … an appendix)
  {subtitle} Creature-Feeling                 the line set under a chapter's title
  {epigraph} text                             an epigraph, one line to a block
  ### 1. The Element of Awefulness            a section heading within a chapter
  text…                                       a paragraph ("+ text…" continues the paragraph before)
  > text…                                     a quotation in small type ("> + " continues one)
  | line                                      a line of verse (consecutive lines are one stanza)
  {verse 7} text                              a numbered verse of the Gita, set with a hanging figure
  {break}                                     a section break (* * *)
  {signature} J. W. H.                        a signature or date line, set to the right
  [n] text…                                   a note at the foot of the page, n its mark as read
  [+] text…                                   the end of a note carried on from the page before
"""
import csv
import os
import re
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
GEOMETRY = ROOT / "proofreading" / "geometry.tsv"
HAND = ROOT / "proofreading" / "hand.md"
OUT = ROOT / "proofreading" / "text.md"



def measure(p):
    """The page's pitches. The text is set at a line pitch of about 100 pixels, the notes at about 75; a note stands
    below a wider space."""
    return {"small": 86, "tie": 0, "tie_size": 0, "note_gap": 118, "continued_gap": 125, "note_pitch": 86}


def scale(p):
    """The page's indents and margins, in pixels of its scan."""
    global VERSE_INDENT, SHORT, INDENT
    VERSE_INDENT, SHORT, INDENT = 270, 130, 80


VERSE_INDENT = 270     # pixels in from the fitted left edge: a line set well in (a centred line)
SHORT = 130            # pixels short of the right edge: a paragraph's last line
INDENT = 80            # pixels in from the fitted left edge: a paragraph's first line (the book's is about 130)
FIRST, LAST = 10, 708
# the Antinomy's pages in two columns, set from hand.md (from p. 423, line 26)
ANTINOMY = set(range(424, 449))  # the Translator's Preface to the Index
# the half-title, title and copyright pages and the Contents (the edition makes its own), and the first edition's
# table of contents (set from hand.md)
SKIP = {4, 8, 9, 14, 15, 16, 17, 18} | ANTINOMY

# Passages set wholly in the smaller type which are text, not quotations (the book has none)
SMALL_TEXT = {}


def h(level, *parts):
    """A heading: its level in the book (1 a Doctrine or a piece of the front or back matter, 2 a Part or a chapter of
    the Method, … 7 a numbered §), and its lines as printed, each part a line; a part beginning with ~ is printed but
    left out of the Contents (a title repeated above a chapter's)."""
    return "#" * level + " " + " | ".join(parts)


# The book's structure, each line checked on the scan: (PDF page, first line, how many lines, what they become).
# Headings are set in the book's own wording, in its Contents' case (the text sets them in capitals).
STRUCTURE = [
    (10, 0, 1, [h(1, "Translator’s Preface")]),
    (13, 30, 2, ["{signature} Norman Kemp Smith.", "{signature} Edinburgh, October 1929."]),
    (23, 0, 2, [h(1, "Motto"), "{center} Baco de Verulamio", "{center} *Instauratio Magna. Praefatio.*"]),
    (24, 0, 3, [h(1, "Dedication"), "{dedication} *To his Excellency*", "{dedication} *The Royal Minister of State*",
                "{dedication} *Baron von Zedlitz*"]),
    (24, 18, 3, ["{signature} Your Excellency’s", "{signature} Humble, most obedient servant,",
                 "{signature} Immanuel Kant"]),
    (26, 0, 1, [h(1, "Preface to First Edition")]),
    (36, 0, 1, [h(1, "Preface to Second Edition")]),
    (60, 0, 3, [h(1, "Introduction"), h(2, "I. ^ The Distinction between Pure and Empirical Knowledge")]),
    (62, 26, 3, [h(2, "II. We are in Possession of Certain Modes of *a priori* Knowledge, and even the Common "
                      "Understanding is never without them")]),
    (64, 26, 3, [h(2, "III. Philosophy stands in need of a Science which shall determine the Possibility, the "
                      "Principles, and the Extent of all *a priori* Knowledge")]),
    (67, 9, 2, [h(2, "IV. ^ The Distinction between Analytic and Synthetic Judgments")]),
    (71, 0, 2, [h(2, "V. ^ In all Theoretical Sciences of Reason Synthetic *a priori* Judgments are contained as "
                     "Principles")]),
    (74, 4, 1, [h(2, "VI. The General Problem of Pure Reason")]),
    (77, 14, 2, [h(2, "VII. The Idea and Division of a Special Science, under the title “Critique of Pure "
                      "Reason” ^")]),
    # I. The Doctrine of Elements
    (82, 0, 4, [h(1, "~Critique of Pure Reason", "I", "Transcendental Doctrine of Elements")]),
    (84, 0, 5, [h(2, "~Transcendental Doctrine of Elements", "First Part", "Transcendental Aesthetic"),
                h(3, "§ 1 ^")]),
    (86, 14, 5, [h(3, "~The Transcendental Aesthetic", "Section I", "Space"),
                 h(4, "§ 2 ^", "Metaphysical Exposition of this Concept")]),
    (91, 7, 2, [h(4, "§ 3 ^", "The Transcendental Exposition of the Concept of Space")]),
    (92, 10, 1, [h(5, "Conclusions from the above Concepts")]),
    (95, 7, 5, [h(3, "~Transcendental Aesthetic", "Section II", "Time"),
                h(4, "§ 4", "Metaphysical Exposition of the Concept of Time ^")]),
    (97, 0, 2, [h(4, "§ 5 ^", "The Transcendental Exposition of the Concept of Time")]),
    (97, 18, 2, [h(4, "§ 6 ^", "Conclusions from these Concepts")]),
    (100, 0, 2, [h(4, "§ 7 ^", "Elucidation")]),
    (103, 14, 2, [h(3, "§ 8 ^", "General Observations on Transcendental Aesthetic")]),
    (111, 33, 1, [h(3, "Conclusion of the Transcendental Aesthetic")]),
    (113, 0, 8, [h(2, "~Transcendental Doctrine of Elements", "Second Part", "Transcendental Logic"),
                 h(3, "Introduction", "Idea of a Transcendental Logic"),
                 h(4, "I", "Logic in General")]),
    (116, 23, 2, [h(4, "II", "Transcendental Logic")]),
    (118, 5, 3, [h(4, "III", "The Division of General Logic into Analytic and Dialectic")]),
    (121, 0, 2, [h(4, "IV", "The Division of Transcendental Logic into Transcendental Analytic and Dialectic")]),
    (123, 0, 3, [h(3, "~Transcendental Logic", "First Division", "Transcendental Analytic")]),
    (124, 0, 2, [h(4, "Book I", "Analytic of Concepts")]),
    (127, 0, 4, [h(5, "~Analytic of Concepts", "Chapter I",
                   "The Clue to the Discovery of all Pure Concepts of the Understanding")]),
    (128, 0, 4, [h(6, "~The Transcendental Clue to the Discovery of all Pure Concepts of the Understanding",
                   "Section 1", "The Logical Employment of the Understanding")]),
    (129, 20, 6, [h(6, "~The Clue to the Discovery of all Pure Concepts of the Understanding", "Section 2", "§ 9 ^",
                    "The Logical Function of the Understanding in Judgments")]),
    # (§ 10, which the note on this page names, stands between the two in B; the scan shows only its space)
    (134, 0, 5, [h(6, "~The Clue to the Discovery of all Pure Concepts of the Understanding", "Section 3", "§ 10 ^",
                   "The Pure Concepts of the Understanding, or Categories")]),
    (138, 28, 1, [h(7, "§ 11 ^")]),
    (141, 4, 1, [h(7, "§ 12")]),
    (143, 0, 7, [h(5, "~The Analytic of Concepts ^", "Chapter II",
                   "The Deduction of the Pure Concepts of Understanding"),
                 h(6, "Section 1", "§ 13 ^", "The Principles of any Transcendental Deduction")]),
    (148, 18, 3, [h(7, "§ 14 ^", "Transition to the Transcendental Deduction of the Categories")]),
    (152, 0, 6, [h(6, "~The Deduction of the Pure Concepts of Understanding ^", "Section 2",
                   "The *a priori* Grounds of the Possibility of Experience")]),
    (154, 4, 1, [h(7, "Preliminary Remark")]),
    (154, 18, 1, [h(7, "1. The Synthesis of Apprehension in Intuition")]),
    (155, 9, 1, [h(7, "2. The Synthesis of Reproduction in Imagination")]),
    (156, 32, 1, [h(7, "3. The Synthesis of Recognition in a Concept")]),
    (161, 6, 2, [h(7, "4. Preliminary Explanation of the Possibility of the Categories, as Knowledge *a priori*")]),
    (164, 0, 4, [h(6, "Section 3", "The Relation of the Understanding to Objects in General, and the Possibility "
                                  "of knowing them *a priori*")]),
    (174, 0, 8, [h(6, "~Deduction of the Pure Concepts of the Understanding ^", "Section 2",
                   "Transcendental Deduction of the Pure Concepts of the Understanding"),
                 h(7, "§ 15", "The Possibility of Combination in General")]),
    (175, 26, 2, [h(7, "§ 16", "The Original Synthetic Unity of Apperception")]),
    (178, 20, 3, [h(7, "§ 17", "The Principle of the Synthetic Unity of Apperception is the Supreme Principle of "
                               "all Employment of the Understanding")]),
    (180, 26, 2, [h(7, "§ 18", "The Objective Unity of Self-Consciousness")]),
    (181, 16, 4, [h(7, "§ 19", "The Logical Form of all Judgments consists in the Objective Unity of the "
                               "Apperception of the Concepts which they contain")]),
    (183, 0, 4, [h(7, "§ 20", "All Sensible Intuitions are subject to the Categories, as Conditions under which "
                              "alone their Manifold can come together in one Consciousness")]),
    (183, 18, 2, [h(7, "§ 21", "Observation")]),
    (184, 32, 3, [h(7, "§ 22", "The Category has no other Application in Knowledge than to Objects of Experience")]),
    (186, 0, 1, [h(7, "§ 23")]),
    (187, 6, 3, [h(7, "§ 24", "The Application of the Categories to Objects of the Senses in General")]),
    (188, 34, 1, ["{break}"]),
    (191, 19, 1, [h(7, "§ 25")]),
    (193, 0, 4, [h(7, "§ 26", "Transcendental Deduction of the Universally Possible Employment in Experience of "
                              "the Pure Concepts of the Understanding")]),
    (196, 30, 3, [h(7, "§ 27", "Outcome of this Deduction of the Concepts of Understanding")]),
    (198, 22, 1, [h(7, "Brief Outline of this Deduction")]),
    (199, 0, 3, [h(4, "~Transcendental Analytic", "Book II", "The Analytic of Principles")]),
    (200, 15, 2, [h(5, "Introduction", "Transcendental Judgment in General")]),
    (203, 0, 5, [h(5, "~Transcendental Doctrine of Judgment", "~(or Analytic of Principles)", "Chapter I",
                   "The Schematism of the Pure Concepts of Understanding")]),
    (213, 0, 4, [h(5, "~Transcendental Doctrine of Judgment", "~(or Analytic of Principles)", "Chapter II",
                   "System of all Principles of Pure Understanding")]),
    (214, 22, 4, [h(6, "~The System of the Principles of Pure Understanding", "Section 1",
                    "The Highest Principle of all Analytic Judgments")]),
    (216, 29, 4, [h(6, "~The System of the Principles of Pure Understanding", "Section 2",
                    "The Highest Principle of all Synthetic Judgments")]),
    (219, 28, 5, [h(6, "~The System of the Principles of Pure Understanding", "Section 3",
                    "Systematic Representation of all the Synthetic Principles of Pure Understanding")]),
    (222, 16, 2, [h(7, "1", "Axioms of Intuition ^")]),
    (222, 19, 1, ["{minor} Proof ^"]),
    (226, 9, 2, [h(7, "2", "Anticipations of Perception ^")]),
    (226, 13, 1, ["{minor} Proof ^"]),
    (233, 21, 2, [h(7, "3", "Analogies of Experience ^")]),
    (233, 26, 1, ["{minor} Proof ^"]),
    (237, 21, 3, [h(8, "A", "First Analogy", "Principle of Permanence of Substance ^")]),
    (238, 0, 0, ["{minor} Proof ^"]),
    (243, 0, 4, [h(8, "B", "Second Analogy", "Principle of Succession in Time, in accordance with the Law of "
                                            "Causality ^")]),
    (243, 6, 1, ["{minor} Proof"]),
    (258, 4, 4, [h(8, "C", "Third Analogy", "Principle of Coexistence, in accordance with the Law of Reciprocity "
                                           "or Community")]),
    (258, 10, 1, ["{minor} Proof"]),
    (264, 0, 0, [h(7, "4", "The Postulates of Empirical Thought in General")]),
    (264, 7, 1, ["{minor} *Explanation*"]),
    (269, 5, 1, [h(8, "Refutation of Idealism")]),
    (270, 0, 1, ["{minor} Thesis"]),
    (270, 4, 1, ["{minor} Proof"]),
    (277, 26, 1, [h(7, "General Note on the System of the Principles ^")]),
    (282, 0, 5, [h(5, "~Transcendental Doctrine of Judgment", "~(Analytic of Principles)", "Chapter III",
                   "The Ground of the Distinction of all Objects in general into Phenomena and Noumena")]),
    (303, 0, 4, [h(5, "Appendix", "The Amphiboly of Concepts of Reflection ^",
                   "~arising from the Confusion of the Empirical with the Transcendental Employment of "
                   "Understanding")]),
    (308, 11, 1, [h(6, "Note to the Amphiboly of Concepts of Reflection")]),
    (315, 30, 1, ["{break}"]),
    (324, 0, 6, [h(3, "~Transcendental Logic", "Second Division", "Transcendental Dialectic"),
                 h(4, "Introduction"), h(5, "I", "Transcendental Illusion")]),
    (327, 21, 5, [h(5, "II", "Pure Reason as the Seat of Transcendental Illusion"), h(6, "A", "Reason in General")]),
    (330, 15, 2, [h(6, "B", "The Logical Employment of Reason")]),
    (332, 0, 0, [h(6, "C", "The Pure Employment of Reason")]),
    (335, 0, 3, [h(4, "~The Transcendental Dialectic", "Book I", "The Concepts of Pure Reason")]),
    (336, 17, 4, [h(5, "~First Book of the Transcendental Dialectic", "Section 1", "The Ideas in General")]),
    (342, 0, 4, [h(5, "~First Book of the Transcendental Dialectic", "Section 2", "The Transcendental Ideas")]),
    (349, 20, 4, [h(5, "~First Book of the Transcendental Dialectic", "Section 3",
                    "System of the Transcendental Ideas")]),
    (354, 0, 3, [h(4, "~The Transcendental Dialectic", "Book II", "The Dialectical Inferences of Pure Reason")]),
    (355, 27, 4, [h(5, "~Second Book of the Transcendental Dialectic", "Chapter I",
                    "The Paralogisms of Pure Reason ^")]),
    (360, 7, 1, [h(6, "First Paralogism: of Substantiality")]),
    (360, 15, 1, [h(7, "Criticism of the First Paralogism of Pure Psychology")]),
    (362, 0, 1, [h(6, "Second Paralogism: of Simplicity")]),
    (362, 5, 2, [h(7, "Critique of the Second Paralogism of Transcendental Psychology")]),
    (368, 9, 1, [h(6, "Third Paralogism: of Personality")]),
    (368, 14, 2, [h(7, "Critique of the Third Paralogism of Transcendental Psychology")]),
    (371, 17, 2, [h(6, "The Fourth Paralogism: of Ideality", "(in regard to Outer Relation)")]),
    (371, 29, 2, [h(7, "Critique of the Fourth Paralogism of Transcendental Psychology")]),
    (379, 35, 2, [h(6, "Consideration of Pure Psychology as a whole, in view of these Paralogisms")]),
    (395, 0, 2, [h(6, "The Paralogisms of Pure Reason ^", "[as Restated in Second Edition]")]),
    (399, 21, 2, [h(7, "Refutation of Mendelssohn’s ^ Proof of the Permanence of the Soul")]),
    (407, 13, 2, [h(7, "Conclusion, in regard to the Solution of the Psychological Paralogism")]),
    (408, 18, 2, [h(7, "General Note on the Transition from Rational Psychology to Cosmology")]),
    (411, 0, 4, [h(5, "~The Transcendental Dialectic", "~Book II", "Chapter II", "The Antinomy of Pure Reason")]),
    (415, 6, 3, [h(6, "~The Antinomy of Pure Reason", "Section 1", "System of Cosmological Ideas")]),
    (449, 0, 2, [h(6, "~The Antinomy of Pure Reason", "Section 3", "The Interest of Reason in these Conflicts")]),
    (457, 27, 4, [h(6, "~The Antinomy of Pure Reason", "Section 4", "The Absolute Necessity of a Solution of the "
                                                                   "Transcendental Problems of Pure Reason")]),
    (463, 0, 3, [h(6, "~The Antinomy of Pure Reason", "Section 5", "Sceptical Representation of the Cosmological "
                                                                  "Questions in the Four Transcendental Ideas")]),
    (466, 17, 4, [h(6, "~The Antinomy of Pure Reason", "Section 6", "Transcendental Idealism as the Key to the "
                                                                   "Solution of the Cosmological Dialectic")]),
    (470, 13, 4, [h(6, "~The Antinomy of Pure Reason", "Section 7", "Critical Solution of the Cosmological Conflict "
                                                                   "of Reason with Itself")]),
    (476, 27, 4, [h(6, "~The Antinomy of Pure Reason", "Section 8", "The Regulative Principle of Pure Reason in its "
                                                                   "Application to the Cosmological Ideas")]),
    (481, 4, 5, [h(6, "~The Antinomy of Pure Reason", "Section 9", "The Empirical Employment of the Regulative "
                                                                  "Principle of Reason, in respect of all "
                                                                  "Cosmological Ideas")]),
    (482, 8, 3, [h(7, "I", "Solution of the Cosmological Idea of the Totality of the Composition of the "
                           "Appearances of a Cosmic Whole")]),
    (486, 0, 2, [h(7, "II", "Solution of the Cosmological Idea of the Totality of Division of a Whole given in "
                            "Intuition")]),
    (488, 25, 3, [h(7, "Concluding Note on the Solution of the Mathematical-transcendental Ideas, and Preliminary "
                       "Observation on the Solution of the Dynamical-transcendental Ideas")]),
    (491, 8, 3, [h(7, "III", "Solution of the Cosmological Idea ^ of Totality in the Derivation of Cosmical Events "
                             "from their Causes")]),
    (494, 18, 2, [h(8, "Possibility of Causality through Freedom, in Harmony with the Universal Law of Natural "
                       "Necessity")]),
    (496, 30, 2, [h(8, "Explanation of the Cosmological Idea of Freedom in its Connection with Universal Natural "
                       "Necessity")]),
    (506, 23, 4, [h(7, "IV", "Solution of the Cosmological Idea of the Totality of the Dependence of Appearances as "
                             "regards their Existence in general")]),
    (510, 18, 1, [h(7, "Concluding Note on the whole Antinomy of Pure Reason")]),
    (512, 0, 6, [h(5, "~Transcendental Dialectic", "~Book II", "Chapter III", "The Ideal of Pure Reason"),
                 h(6, "Section 1", "The Ideal in General")]),
    (514, 29, 4, [h(6, "~Chapter III", "Section 2", "The Transcendental Ideal", "(Prototypon Transcendentale)")]),
    (522, 6, 4, [h(6, "~Chapter III", "Section 3", "The Arguments of Speculative Reason in Proof of the Existence of "
                                                  "a Supreme Being")]),
    (527, 23, 4, [h(6, "~Chapter III", "Section 4", "The Impossibility of an Ontological Proof of the Existence of "
                                                   "God")]),
    (534, 18, 4, [h(6, "~Chapter III", "Section 5", "The Impossibility of a Cosmological Proof of the Existence of "
                                                   "God")]),
    (541, 22, 3, [h(7, "Discovery and Explanation", "of the Dialectical Illusion in all Transcendental Proofs of the "
                                                    "Existence of a Necessary Being")]),
    (545, 6, 3, [h(6, "~Chapter III", "Section 6", "The Impossibility of the Physico-theological Proof")]),
    (552, 0, 3, [h(6, "Section 7", "Critique of all Theology based upon Speculative Principles of Reason")]),
    (559, 0, 3, [h(4, "Appendix to the Transcendental Dialectic",
                   "The Regulative Employment of the Ideas of Pure Reason")]),
    (576, 8, 2, [h(5, "The Final Purpose of the Natural Dialectic of Human Reason")]),
    # II. The Doctrine of Method
    (598, 0, 2, [h(1, "II", "Transcendental Doctrine of Method")]),
    (600, 0, 1, [h(2, "~Transcendental Doctrine of Method", "Introduction")]),
    (601, 10, 3, [h(2, "~Transcendental Doctrine of Method", "Chapter I", "The Discipline of Pure Reason")]),
    (603, 25, 4, [h(3, "~Chapter I", "Section 1", "The Discipline of Pure Reason in its Dogmatic Employment")]),
    (620, 4, 4, [h(3, "~Chapter I", "Section 2", "The Discipline of Pure Reason in respect of its Polemical "
                                                "Employment")]),
    (632, 22, 2, [h(4, "The Impossibility of a Sceptical Satisfaction of Pure Reason in its Internal Conflicts")]),
    (639, 30, 4, [h(3, "~Chapter I", "Section 3", "The Discipline of Pure Reason in regard to Hypotheses")]),
    (648, 0, 6, [h(3, "~Chapter I", "Section 4", "The Discipline of Pure Reason in regard to its Proofs")]),
    (656, 0, 0, [h(2, "~The Transcendental Doctrine of Method", "Chapter II", "The Canon of Pure Reason")]),
    (657, 19, 4, [h(3, "~The Canon of Pure Reason", "Section 1", "The Ultimate End of the Pure Employment of our "
                                                                "Reason")]),
    (662, 0, 3, [h(3, "Section 2", "The Ideal of the Highest Good, as a Determining Ground of the Ultimate End of "
                                   "Pure Reason")]),
    (662, 19, 3, ["{center} 1. What can I know?", "{center} 2. What ought I to do?", "{center} 3. What may I hope?"]),
    (672, 0, 2, [h(3, "Section 3", "Opining, Knowing, and Believing")]),
    (680, 0, 3, [h(2, "~The Transcendental Doctrine of Method", "Chapter III", "The Architectonic of Pure Reason")]),
    (693, 0, 3, [h(2, "~The Transcendental Doctrine of Method", "Chapter IV", "The History of Pure Reason")]),
    (698, 0, 1, [h(1, "Index")]),
]
SECTIONS = {}
FIGURE_PLACES = []
STRUCTURE += FIGURE_PLACES
LINE_STARTS = {}
# passages set from hand.md in place of the page's lines from the first to the one before the second (None: to the
# page's end)
HAND_LINES = {20: [(0, None)], 22: [(0, None)], 58: [(0, 17)], 130: [(0, 13)], 136: [(13, 37)],
              221: [(20, 29)], 423: [(26, None)], 322: [(28, None)], 357: [(28, 35)], 358: [(0, 1)], 403: [(0, 4)], 419: [(14, 26)]}
# passages from hand.md set after a page's text: the leaf of pp. 392-393, missing from the scan ("<!-- Page P:999 -->")
AFTER_PAGE = {420}
# notes the search does not find by their type: (page) -> the first words of the note's first line (None: no note)
NOTES_AT = {23: "^ [This motto", 211: "1 [In the text", 58: "1 [This is the table", 144: "1 [Gelegenheits", 313: "1 [Grille", 68: "^ [mir added", 102: "^ [subsistierend", 400: "• Some philosophers", 492: "“[Willkür", 518: "“[eigentliche"}
NOTE_RUN_ON = []
# a note's later paragraph whose first line the search takes for a note of its own: (page, as read)
NOTE_GOES_ON = []
# a line within a note that begins with a figure, which the search takes for a note of its own
NOT_A_NOTE = []
STANZA_BEFORE = []
VERSE_SET_IN = []
VERSE_AT = {}      # PDF page: its lines (first, last) of verse the indent does not show
BESIDE_FIGURE = {}
CARRY_ON = []      # lines that carry on their paragraph, though nothing in the reading says so
NEW_PARAGRAPH = []
PROSE_LINES = []
# the printer's gathering marks at the foot of a page: a letter or two, with a figure before them (2B, X, 2M)
GATHERING_MARK = re.compile(r"(?:\d\s?)?[A-Z]{1,2}")
MARK = r"(?:[*°®•†‡^]|\d{1,2})"
# note lines whose superior figure the readings took for a quotation mark or dropped: (page, as read) -> as printed
NOTE_MARKS = {(23, "[This motto"): "^ [This motto"}
MARGIN = ROOT / "proofreading" / "margin-notes.md"      # (the book has none: its margins carry the A and B pages)
NOTE_OPEN, NOTE_CLOSE = "⟦", "⟧"
MARGIN_AT = {}


SECTION_NUMBER = re.compile(r"[\dIlOoSgziІбЗ]{1,2} ?[.,:;·•-]")
LOOKALIKE = str.maketrans("IlOoSgziІбЗ", "11005921163")


def same_start(a, b):
    """Two readings of a line's beginning: the same, or nearly (the readings differ in a letter or two)."""
    import difflib
    a, b = re.sub(r"\W", "", a), re.sub(r"\W", "", b)
    n = min(30, len(a), len(b))
    if n < 12:                 # a short line ("philosophy?") is the same only if the other is as short
        return a == b
    a, b = a[:n], b[:n]
    return bool(a and b) and (a == b or difflib.SequenceMatcher(None, a, b).ratio() > 0.8)


# section numbers neither reading has, each read on the scan: (PDF page, the next line's first words) -> number
SECTION_AT = {}


def vision_sections(p):
    """The section numbers Vision reads on the page, each on a line of its own: [(number, the next line's start)].
    The Archive's reading, and so the vote, often drops such a line. (This book has none: Vision's numbers here are
    the page numbers of the head.)"""
    return []
    import reconcile
    rows = [t.strip() for _, t in reconcile.vision_rows(p)] if (reconcile.VISION / f"{p:04d}.tsv").exists() else []
    out = []
    for k, t in enumerate(rows[:-1]):
        if SECTION_NUMBER.fullmatch(t):
            # the next line of text (Vision sometimes gives the running head after a number at the page's top)
            nxt = next((r for r in rows[k + 1:] if re.search(r"[a-z]", r)), "")
            out.append((t[:-1].strip().translate(LOOKALIKE).lstrip("0"), nxt))
    return out + [(n, w) for (q, w), n in SECTION_AT.items() if q == p]


def margin_notes():
    """The A and B pages in the margins (scripts/margins.py): {PDF page: [(top, "A 123")]}, each set at the line of
    text whose top is nearest its own."""
    import margins
    out = {}
    for p, refs in margins.notes().items():
        if p not in ANTINOMY:
            out[p] = [(top, t) for top, t in refs if not (p == 423 and top > 3000)]    # (set in hand.md)
    return out


A_TEXT_NOTED = set()      # the pages with a note that gives the first edition's text
A_TEXT_NOTE = re.compile(r"^\S{0,2}\s?\[(?:In [AB]\b|In the first edition|This heading|The next|The following|Note added|"
                         r"This (?:paragraph|note|sentence|passage)|[^\]]*(?:substituted in B|omitted in B|in place of))")
NOTE_OPENER = re.compile(r"^\S{0,2}\s?\[[^\]]+\]")      # a translator's note, its mark garbled or lost
NOTE_START = re.compile(rf"^{MARK}(?!\s*[A-Z]{{3,}}[ ,‘’])(?:\s+(?=\S)|(?=[A-ZÀ-Ý“‘(”’]))")   # not an address ("46 GREEN STREET")


def page_sizes():
    """{PDF page: (width, height)} of the hOCR's pages."""
    import reconcile
    out = {}
    for vol, path in reconcile.HOCR.items():
        for n, page in enumerate(path.read_text(encoding="utf-8").split('<div class="ocr_page"')[1:]):
            if n not in reconcile.PDF_OF[vol]:
                continue
            w, h = re.search(r"bbox \d+ \d+ (\d+) (\d+)", page).groups()
            out[vol + reconcile.PDF_OF[vol][n]] = (int(w), int(h))
    return out


def unmerge(g, pages):
    """The hOCR now and then boxes two or three lines as one, which hides a paragraph's indent and its short last
    line: each such line takes the box of the line of Vision's reading most like it (Vision boxes every line), or
    failing one, its share of the merged box."""
    import difflib
    import reconcile
    sizes = None
    byp = {}
    for (p, i), x in g.items():
        byp.setdefault(p, {})[i] = x
    for p, d in byp.items():
        ks = sorted(d)
        runs, j = [], 0
        while j < len(ks):
            k = j
            while k + 1 < len(ks) and ks[k + 1] == ks[k] + 1 and d[ks[k + 1]][:4] == d[ks[j]][:4]:
                k += 1
            if k > j:
                runs.append(ks[j:k + 1])
            j = k + 1
        if not runs:
            continue
        sizes = sizes or page_sizes()
        W, H = sizes[p]
        rows = reconcile.vision_rows(p)
        lines = pages[p].split("\n")
        for run in runs:
            x0, y0, x1, y1, size = d[run[0]]
            for n, i in enumerate(run):
                def like(r):
                    return difflib.SequenceMatcher(None, lines[i], r[1]).ratio()
                cands = [r for r in rows if y0 / H - 0.01 <= r[0][1] <= y1 / H + 0.01]
                best = max(cands, key=like, default=None)
                if best and like(best) > 0.7:
                    b = best[0]
                    g[p, i] = (round(b[0] * W), round(b[1] * H), round(b[2] * W), round(b[3] * H), size)
                else:
                    h = (y1 - y0) / len(run)
                    g[p, i] = (x0, round(y0 + n * h), x1, round(y0 + (n + 1) * h), size)
    return g


def geometry(pages=None):
    g = {}
    with GEOMETRY.open(encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            g[int(r["pdf"]), int(r["line"])] = (int(r["x0"]), int(r["y0"]), int(r["x1"]), int(r["y1"]), float(r["size"]))
    pages = pages or text.load()
    return by_vision(unmerge(g, pages), pages)


def whole_rows(rows):
    """Vision now and then reads a printed line as two or three pieces side by side: each such row is put together."""
    rows = sorted(rows, key=lambda r: r[0][0])
    out = []
    for b, t in rows:
        h = b[3] - b[1]
        for k, (c, u) in enumerate(out):
            if abs((c[1] + c[3]) / 2 - (b[1] + b[3]) / 2) < 0.4 * h and b[0] >= c[2] - 0.01:
                out[k] = ((c[0], min(c[1], b[1]), b[2], max(c[3], b[3])), u + " " + t)
                break
        else:
            out.append((b, t))
    return out


def by_vision(g, pages):
    """The hOCR's boxes of this scan lose a line's first words in the shadow of the gutter, which makes a full line
    look set in: each line takes the left and right of Vision's line of the same words nearby, where there is one (Vision boxes
    every line, and keeps the shadowed words)."""
    import difflib
    import reconcile
    sizes = page_sizes()
    byp = {}
    for (p, i), x in g.items():
        byp.setdefault(p, []).append(i)
    for p, ids in byp.items():
        if p not in pages or p not in sizes:
            continue
        W, H = sizes[p]
        rows = whole_rows(reconcile.vision_rows(p))
        lines = pages[p].split("\n")
        for i in ids:
            if i >= len(lines) or not lines[i].strip():
                continue
            x0, y0, x1, y1, size = g[p, i]
            near = [r for r in rows if abs(r[0][1] * H - y0) < 120]
            sm = difflib.SequenceMatcher(None, "", lines[i], autojunk=False)
            best, score = None, 0.75
            for b, t in near:
                sm.set_seq1(t)
                if sm.real_quick_ratio() > score and sm.quick_ratio() > score:
                    r = sm.ratio()
                    if r > score:
                        best, score = b, r
            if best:
                g[p, i] = (round(best[0] * W), y0, round(best[2] * W), y1, size)     # the hOCR's pitch is the steadier
    return g


def hand_pages():
    """{(PDF page, first line): [blocks]} from proofreading/hand.md, each passage under "<!-- Page P:A -->" (lines
    beginning with % are comments; a line's "⏎" is a line break within a note)."""
    if not HAND.exists():
        return {}
    out, cur = {}, None
    for line in HAND.read_text(encoding="utf-8").splitlines():
        m = re.fullmatch(r"<!-- Page (\d+):(\d+) -->", line.strip())
        if m:
            cur = out.setdefault((int(m.group(1)), int(m.group(2))), [])
        elif re.fullmatch(r"<!-- Page p?\d+ -->", line.strip()) and cur is not None:
            cur.append("\n" + line.strip() + "\n")          # a page begins within the passage
        elif line.strip() and cur is not None and not line.startswith("%"):
            cur.append(line.replace("⏎", NOTE_LINE))
    return out


def left_edge(rows):
    """The left edge of the text as a line x = a + b*y, fitted to the lines that are not set in."""
    pts = [(y, x) for x, y in rows]
    for _ in range(3):
        if len(pts) < 3:
            break
        ys, xs = zip(*pts)
        my, mx = statistics.mean(ys), statistics.mean(xs)
        vy = sum((y - my) ** 2 for y in ys) or 1
        b = sum((y - my) * (x - mx) for y, x in pts) / vy
        a = mx - b * my
        res = [x - (a + b * y) for y, x in pts]
        keep = [(y, x) for (y, x), r in zip(pts, res) if r < 20]
        if len(keep) == len(pts):
            break
        pts = keep
    ys, xs = zip(*pts) if pts else ((0,), (0,))
    my, mx = statistics.mean(ys), statistics.mean(xs)
    vy = sum((y - my) ** 2 for y in ys) or 1
    b = sum((y - my) * (x - mx) for y, x in pts) / vy
    return lambda y: mx + b * (y - my)


def gaps(rows):
    """For each row, the pitch to the row before and after (None where a row has no box or the boxes are merged).
    A run of merged boxes takes the pitch above and below the run."""
    ys = [x[1] if x else None for _, _, x in rows]
    before = [ys[j] - ys[j - 1] if j and ys[j] is not None and ys[j - 1] is not None and ys[j] > ys[j - 1] else None
              for j in range(len(ys))]
    return before, before[1:] + [None]


def small_flags(rows, m, skip=()):
    """For each row, whether it is set in the smaller type. A line in the smaller type stands closer to its neighbour
    (about 53 pixels against 62); but a short line's box often starts lower than the type (no capital or ascender),
    so one close pitch proves nothing: it takes a run of three such lines, or two that also read small."""
    before, after = gaps(rows)
    cand = [j not in skip and (any(d is not None and d <= m['small'] for d in (b, a))
                               or (b is None and a is None and x is not None and x[4] < m['tie_size']))   # merged boxes
            for j, ((_, _, x), b, a) in enumerate(zip(rows, before, after))]
    flags = [False] * len(rows)
    j = 0
    while j < len(rows):
        if not cand[j]:
            j += 1
            continue
        k = j + 1
        while k < len(rows) and cand[k] and (before[k] is None or before[k] < m['note_gap']):   # a space ends a run
            k += 1
        sizes = [rows[i][2][4] for i in range(j, k) if rows[i][2]]
        inner = [before[i] for i in range(j + 1, k) if before[i] is not None]
        close = not inner or sum(inner) / len(inner) <= m['small']     # pitches that only alternate are noise
        quoted = rows[j][1][:1] in "‘“" and j > 0 and rows[j - 1][1].rstrip().endswith(":")    # an introduced quotation
        if close and k - j >= 2:      # (the readings' type size is no guide in this book: two close lines suffice)
            for i in range(j, k):
                flags[i] = True
        j = k
    return flags


def box(x, l):
    """A line's box, or None where the readings boxed a speck instead (far narrower than the line's letters)."""
    return None if x and len(l.strip()) > 3 and x[2] - x[0] < 10 * len(l.strip()) else x


def same_row(p, lines, g):
    """The readings now and then give one printed line as two, its halves side by side: each such pair is joined into
    the first line, which takes both boxes, and the second is left empty (so the page's line numbers stand)."""
    for i in range(len(lines) - 1):
        a, b = g.get((p, i)), g.get((p, i + 1))
        if not (a and b and lines[i].strip() and lines[i + 1].strip()):
            continue
        overlap = min(a[3], b[3]) - max(a[1], b[1])
        if overlap < 0.5 * min(a[3] - a[1], b[3] - b[1]):
            continue
        if b[0] >= a[2] - 25:
            lines[i] = lines[i].rstrip() + " " + lines[i + 1].strip()
        elif b[2] <= a[0] + 25:
            lines[i] = lines[i + 1].rstrip() + " " + lines[i].strip()
        else:
            continue
        g[p, i] = (min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3]), a[4])
        lines[i + 1] = ""
        del g[p, i + 1]
    return lines


NOTED = {}      # page -> the last line of the notes at its foot, as classify finds them


def carried(p, row, edge):
    """Whether a line can carry on a note from the page before: that page has notes, and the line is not set in as
    a paragraph's first line (Myers sets his cases in small type below a space, as a carried-on note stands)."""
    i, l, x = row
    if p - 1 not in NOTED:
        return False
    if re.match(r"[a-z]", l.strip()):
        return True
    return not re.search(r"[.?!][”’)\]]*\s*$", NOTED[p - 1]) and not (x and x[0] - edge(x[1]) > INDENT)


def classify(p, lines, g, taken):
    """{line: (kind, text, geometry, indent, ends)} for a page's lines not in `taken` (headings and hand-set lines,
    laid out elsewhere); kinds: body, small, verse, note. The gathering mark at the page's foot is left out."""
    rows = [(i, l, box(g.get((p, i)), l)) for i, l in enumerate(lines) if i not in taken and l.strip()]
    while rows and (GATHERING_MARK.fullmatch(rows[-1][1].strip()) or len(rows[-1][1].strip()) <= 4):
        rows.pop()
    m = measure(p)
    boxed = [r[2] for r in rows if r[2]]
    widest = max((x[2] - x[0] for x in boxed), default=0)
    edge = left_edge([(x[0], x[1]) for x in boxed if x[2] - x[0] >= 0.85 * widest] or [(x[0], x[1]) for x in boxed])
    # verse (and lines set like it: a centred attribution): set in well beyond a paragraph's indent
    beside = {j for j, (i, _, x) in enumerate(rows) if p in BESIDE_FIGURE and BESIDE_FIGURE[p][0] <= i <= BESIDE_FIGURE[p][1]}
    # (a prose line whose box the readings began too far in still reaches the right edge; a line of verse stops short)
    full = sorted(x[2] for x in boxed)[len(boxed) * 3 // 4] if boxed else 0
    verse = {j for j, (i, _, x) in enumerate(rows) if x and x[0] - edge(x[1]) > VERSE_INDENT and full - x[2] > 30
             or p in VERSE_AT and VERSE_AT[p][0] <= i <= VERSE_AT[p][1]} - beside
    verse -= {j for j, (i, l, x) in enumerate(rows) if any(p == q and l.strip().startswith(w) for q, w in PROSE_LINES)}
    flags = small_flags(rows, m, verse)
    body = [(x[0], x[1]) for j, ((i, l, x), s) in enumerate(zip(rows, flags)) if x and not s and j not in verse]
    edge = left_edge(body or [(r[2][0], r[2][1]) for r in rows if r[2]])
    widths = sorted(x[2] for j, ((i, l, x), s) in enumerate(zip(rows, flags)) if x and not s and j not in verse)
    right = widths[len(widths) * 3 // 4] if widths else max((r[2][2] for r in rows if r[2]), default=0)
    # the notes: the foot of the page below a space (wider than any pitch within the text), every line of it in the
    # smaller type and at least one beginning a note; lines above its first figure carry on a note from the page before
    before, _ = gaps(rows)
    smallish = [f or j in verse or (x is not None and x[4] < m['tie_size']) or NOTE_START.match(l) is not None
                or (before[j] is not None and before[j] <= m['small'] + 3)     # a note's line read in the body's size
                for j, (f, (_, l, x)) in enumerate(zip(flags, rows))]
    if rows and rows[-1][2] and right - rows[-1][2][2] > SHORT and len(rows) > 1 and smallish[-2]:
        smallish[-1] = True          # the last line of a note, short, whose box stands off from the line above
    notes_from = len(rows)
    for j in range(len(rows) - 1, -1, -1):
        if not smallish[j]:
            break
        if NOTE_START.match(rows[j][1]) and (before[j] is None or before[j] >= m['note_gap']):
            notes_from = j
        elif carried(p, rows[j], edge) and before[j] is not None and before[j] >= m['continued_gap'] and \
                (flags[j] or j in verse) and j and \
                rows[j - 1][0] == rows[j][0] - 1 and not rows[j - 1][1].rstrip().endswith(":") and \
                any(NOTE_START.match(rows[k][1]) for k in range(j + 1, len(rows))):     # (after a colon: a quotation)
            notes_from = j
    if notes_from == len(rows):
        # a note's line read in the body's size stops the search from the foot: take the first figure below a space
        # whose lines below stand at the notes' pitch
        for j, (i, l, x) in enumerate(rows):
            if NOTE_START.match(l) and before[j] is not None and before[j] >= m['note_gap']:
                inner = [b for b in before[j + 1:] if b is not None and b > 20]
                if not inner or statistics.median(inner) <= m['note_pitch']:
                    notes_from = j
                    break
    if notes_from == len(rows):
        # a note carried on from the page before, with no figure: small type to the foot, below a wide space
        for j in range(1, len(rows)):
            if carried(p, rows[j], edge) and before[j] is not None and before[j] >= m['continued_gap'] and \
                    all(smallish[j:]) and flags[j]:
                notes_from = j
                break
    if notes_from == len(rows):
        # the notes' smaller type, where the space above them is no wider than the text's pitch (a page scanned
        # smaller): the run of small lines at the foot, from one that opens a note ("^ [Wechsel.]", "[Formen.]")
        sized = [x[4] for _, _, x in rows if x]
        med = statistics.median(sized) if sized else 0
        j = len(rows)
        while j and rows[j - 1][2] and rows[j - 1][2][4] < 0.89 * med:
            j -= 1
        opens = [k for k in range(j, len(rows)) if NOTE_START.match(rows[k][1]) or NOTE_OPENER.match(rows[k][1])]
        if opens and len(rows) - j <= 45:
            notes_from = opens[0] if opens[0] == j or not carried(p, rows[j], edge) else j
    if p in NOTES_AT:       # None: the page has no notes
        notes_from = len(rows) if NOTES_AT[p] is None else \
            next(j for j, r in enumerate(rows) if r[1].lstrip().startswith(NOTES_AT[p]))
    # a note that gives the first edition's text ("* [In A follows the passage, omitted in B:]"), which the book
    # sets in the text's type, below a wide space: the notes begin there
    for j, (i, l, x) in enumerate(rows[:notes_from]):
        two = l + " " + (rows[j + 1][1] if j + 1 < len(rows) else "")      # (the opening may take two lines)
        if A_TEXT_NOTE.match(two) and before[j] is not None and before[j] >= m['note_gap']:
            notes_from = j
            break
    # a note of Kant's above the translator's, in the body's type: its mark, below a wide space
    for j in range(1, notes_from):
        if NOTE_START.match(rows[j][1]) and before[j] is not None and before[j] >= m['note_gap'] and \
                rows[j - 1][0] == rows[j][0] - 1 and not re.match(r"\d", rows[j][1]):
            notes_from = j
            break
    # its text carried on to the next page, at the head of the notes: below a space twice the pitch, with nothing
    # (a heading) between
    carried_on = False
    if p - 1 in A_TEXT_NOTED:
        for j in range(1, notes_from):
            if before[j] is not None and before[j] >= 170 and rows[j - 1][0] == rows[j][0] - 1:
                notes_from = j
                carried_on = True
                break
    if carried_on or any(A_TEXT_NOTE.match(rows[j][1] + " " + (rows[j + 1][1] if j + 1 < len(rows) else ""))
                         for j in range(notes_from, len(rows))):
        A_TEXT_NOTED.add(p)
    for j in range(notes_from, len(rows)):
        flags[j] = True
    if notes_from < len(rows):
        NOTED[p] = rows[-1][1]
    out, prev_line, prev_short = {}, "", False
    for j, (i, l, x) in enumerate(rows):
        # (the book sets nothing in the body in smaller type: a close pitch there is a pencil mark or a speck)
        kind = "note" if j >= notes_from else "verse" if j in verse else "body"
        ind = (x[0] - edge(x[1])) if x and j not in beside else 0
        short = bool(x) and right - x[2] > SHORT
        ends = short and re.search(r"[.?!:’”)\]]\W*$", l) is not None
        # a line set in after a full line that breaks off mid-sentence is not a new paragraph
        if kind != "note" and prev_line and not prev_short and re.search(r"[A-Za-zà-ž,;-]$", prev_line):
            ind = 0
        prev_line, prev_short = l, short
        out[i] = (kind, l, x, ind, ends)
    return out


def unbroken_words(pages):
    """The words the book prints whole, and the compounds it prints with a hyphen within a line."""
    whole = {w.lower() for x in pages.values() for w in re.findall(r"(?<![-\w’])[A-Za-zÀ-žāēīōū]+(?![-\w’])", x)}
    compounds = {c.lower() for x in pages.values() for c in re.findall(r"[A-Za-zÀ-žāēīōū]+-[A-Za-zÀ-žāēīōū]+", x)}
    return whole, compounds


_DICT = None
SUFFIXES = ("s", "es", "ed", "d", "ing", "ly", "al", "ally", "ness", "ity", "ities", "ism", "ist", "ists", "ion", "ions",
            "ive", "ively", "ies", "ied", "er", "ers", "ment", "ments", "ical", "ically", "ize", "izes", "ized", "ization",
            "able", "ability", "ibility", "ous", "ously")


LOOKUPS = ROOT / "proofreading" / "dictionary.tsv"   # every answer the word list gave, so a build needs no word list
_SEEN = None


def in_dictionary(w):
    """The system's word list, with the common endings. Each answer is kept in proofreading/dictionary.tsv, which
    is all a machine without the word list (the CI) has to go on."""
    global _DICT, _SEEN
    w = w.lower()
    if _SEEN is None:
        _SEEN = {}
        if LOOKUPS.exists():
            for line in LOOKUPS.read_text(encoding="utf-8").splitlines()[1:]:
                k, v = line.split("\t")
                _SEEN[k] = v == "yes"
    if w in _SEEN:
        return _SEEN[w]
    words = Path("/usr/share/dict/words")
    if not words.exists():
        sys.exit(f"{w!r} is not in {LOOKUPS.name}, and there is no word list here: run the scripts on macOS and "
                 "commit what they write")
    if _DICT is None:
        _DICT = {x.strip().lower() for x in open(words, encoding="utf-8")}
    found = False
    for v in {w, w.replace("our", "or"), w.replace("ll", "l")}:      # British spellings
        if v in _DICT or any(v.endswith(x) and (v[:-len(x)] in _DICT or v[:-len(x)] + "e" in _DICT
                                                or v[:-len(x)] + "y" in _DICT) for x in SUFFIXES):
            found = True
            break
    _SEEN[w] = found
    LOOKUPS.write_text("word\tin the word list\n" + "".join(f"{k}\t{'yes' if v else 'no'}\n" for k, v in sorted(_SEEN.items())),
                       encoding="utf-8")
    return found


NOTE_LINE = "\u2028"    # a line break within a note (notes are one line each): before each line of verse in a note
                        # ("| " then the line) and before the prose that follows it


# Words broken at a line end that the dictionary does not know (Latin, German, names), checked on the scan: JOIN
# are one word, KEEP are hyphenated. proofreading/hyphens.md lists every hyphen kept at a line end.
JOIN = {
    "Appear-ances", "Con-cepts", "Wechsel-wirkung", "ad-vence", "ampli-tudinis", "appear-ances", "character-ised",
    "com-pletelyadequate", "con-cepts", "con-sequens", "con-struct", "hypos-tatises", "ideals-sievenden", "in-nabilis",
    "intus-susceptionem", "intuż-tion", "mem-ber", "meta-physica", "moral-ised", "op-posite", "polysyllo-gistica",
    "prin-cipleto", "prosyllo-gismos", "quae-stiones", "re-putans", "recog-nising", "recognis-ing", "sensi-tivum",
    "refuta-tions", "condi-tions",
}
KEEP = set()
KEPT = []
HYPHENS = ROOT / "proofreading" / "hyphens.md"


def join_lines(a, b, words):
    """Join a printed line to the next; a word broken at the line end loses its hyphen unless the book prints it
    with one within a line, or neither the book nor the dictionary has it whole."""
    if not a:
        return b
    if a.endswith("-") and not a.endswith("--"):
        whole, compounds = words
        m_pre = re.match(r"((?:⟦[^⟧]*⟧)+)", b)
        b_marks = m_pre.group(1) if m_pre else ""
        b_body = b[len(b_marks):]
        m1 = re.search(r"([A-Za-zÀ-žāēīōū]+)-$", a)
        m2 = re.match(r"([A-Za-zÀ-žāēīōū]+)", b_body)
        if m1 and m2:
            w1, w2 = m1.group(1).lower(), m2.group(1).lower()
            if f"{w1}-{w2}" in {w.lower() for w in JOIN} or f"{w1}-{w2}" not in compounds and f"{w1}-{w2}" not in KEEP and \
                    (w1 + w2 in whole or in_dictionary(w1 + w2)):
                return a[:-len(m1.group(1)) - 1] + b_marks + m1.group(1) + b_body
            KEPT.append(f"{m1.group(1)}-{m2.group(1)}")
        return a + b
    if re.search(r"\b[A-Z]——$", a) and re.match(r"[a-zà-ÿ]", b):
        return a + " " + b                               # a name left blank, then the sentence goes on: "d’E—— avait"
    if a.endswith(("—", "‘", "“")) or b.startswith("—") and not b.startswith("——"):
        return a + b                                     # a dash at either end of a line: "it seems to me / —to"
    return a + " " + b


DATELINE = re.compile(rf"(?:{text.MONTHS}|\b\d{{1,2}}(?:st|nd|rd|th)?)\b.*\d{{4}}\b[^a-z]*$|^\d{{1,2}}/\d{{1,2}}/\d{{2,4}}|^\(?(?:{text.MONTHS})\b.{{0,12}}$")


# the pages whose lines set in are verse (or an inscription, or automatic writing given line by line)
VERSE_PAGES = set()      # (the book has no verse: a line set in is centred, or a note)


def run_in_numbers(out):
    """A section's number the book sets at the head of its first paragraph ("I. What can it be"), which the
    paragraph keeps beside the {section} heading made of it: taken off the paragraph."""
    number = None
    for k, o in enumerate(out):
        m = re.match(r"\{section\} (\d+)$", o)
        if m:
            number = m.group(1)
            continue
        if not o.strip() or o.startswith("<!--"):
            continue
        if number:
            m = re.match(r"([\dIlOoSgzi]{1,3}) ?[.,] (?=\S)", o)
            if m and m.group(1).translate(LOOKALIKE).lstrip("0") == number:
                out[k] = o[m.end():]
        number = None
    return out


def rejoin_centred(out):
    """A line taken as centred that a paragraph goes on from (the next line begins in lower case, or the line has no
    end) is the paragraph's first line: it joins it. A section's number opening it says so too."""
    res = []
    for k, o in enumerate(out):
        if o.startswith("{center} "):
            t = o[9:]
            nxt = next((x for x in out[k + 1:] if x.strip() and not x.startswith("<!--")), "")
            body = nxt[2:] if nxt.startswith("> ") else nxt
            if body.startswith("+ "):
                body = body[2:]
            if nxt.startswith("{center} ") and re.match(r"[a-z]", nxt[9:]):
                # two lines of one sentence, each taken as centred: a paragraph
                res.append(t + "\u0000")
                continue
            if re.fullmatch(r"[A-Z .\u2003—]+", t) or t.endswith("*"):   # capitals, or italics, set out on their own
                res.append(o)
                continue
            if (nxt and not nxt.startswith(("{", "#", "|", "[")) and
                    (re.match(r"[a-z]", body) or t.endswith(("-", ",")) or re.match(r"\d{3}\. ", t) or
                     not re.search(r"[.?!:;”’)\]—]$", t))):
                res.append(("> " if nxt.startswith("> ") else "") + t + "\u0000")     # joined below
                continue
        res.append(o)
    joined = []
    for o in res:
        if joined and joined[-1].endswith("\u0000") and not o.startswith("<!--") and o.strip():
            head = joined.pop()[:-1]
            body = o[2:] if o.startswith("> ") else o
            body = body.removeprefix("{center} ")
            if body.startswith("+ "):
                body = body[2:]
            joined.append(head[:-1] + body if head.endswith("-") else head + " " + body)
        else:
            joined.append(o)
    return [o[:-1] if o.endswith("\u0000") else o for o in joined]


# a signature, a date or an address set at the right of a paragraph's last line, where it had room: read as part of
# the line (a dateline may run on into the letter it heads; a note's figure may stand between)
RUN_IN_SIGNATURE = re.compile(
    r"(?:(?<=[.!?’”:—)\],])(?P<mark> [1-9])? ?|^(?:> )?(?=«))(?:[«<“\"‘]+ ?|(?<= )” ?)+"
    r"(?P<tail>(?P<name>[A-Z][A-Za-z.,’'\- ]*?[A-Z]{2,}[A-Za-z.,’'\- ]*?)|(?P<initials>[A-Z]\.(?: ?[A-Z]\.)+)"
    r"|(?P<date>(?:[A-Z0-9][\w.,’ ]{0,40}?)?\d{4})"
    r"|(?P<address>(?:\d+, )?[A-Z][a-z]+(?: [A-Z][a-z]+)*(?:, [A-Z][a-z]+(?: [A-Z][a-z]+)*)+))"
    r"(?P<end>[.,]?(?: ?[”\"])?\.?(?: ?“$)?)(?:$|[ \u2028](?=[“‘] ?[A-Z])|(?<=[”\"])[ \u2028](?=[A-Z]))")


def split_signatures(out):
    """Set on a line of its own a signature, date or address that ends a paragraph's text (see RUN_IN_SIGNATURE)."""
    res = []
    for o in out:
        if o.startswith(("{signature} « ", "{center} « ")):     # an opening quotation mark read as «
            o = re.sub(r" ?[“\"]$", "”", o.replace("« ", "“", 1))
        m = None if o.startswith(("{", "[", "<!--", "#", "|")) else RUN_IN_SIGNATURE.search(o)
        if m:
            tail = m.group("tail").strip()
            letters = [c for c in tail if c.isalpha()]
            name = (m.group("name") is not None and sum(c.isupper() for c in letters) >= 0.6 * len(letters)) \
                or m.group("initials") is not None
            date = m.group("date") is not None and (DATELINE.search(tail) or re.fullmatch(r"\d{4}", tail))
            address = m.group("address") is not None and (m.end() == len(o) or o[m.end():].lstrip().startswith("“"))
            if name or date or address:
                end = m.group("end").replace(" ", "")
                stop = "." if "." in end or tail.endswith(".") else ""
                close = "”" if name and re.search(r"[”“\"]", end) else ""
                if o[:m.start()].strip() not in ("", ">"):
                    res.append(o[:m.start()] + (m.group("mark") or ""))
                sig = len(res)
                res.append(None)
                rest = o[m.end():].strip()
                if name and not close and rest.startswith("“") and not re.search(r"[”’]\W*$", rest):
                    rest, close = rest[1:].lstrip(), "”"      # the signature's closing quotation mark, read as “
                res[sig] = "{signature} “" + small_caps(tail.rstrip(".")) + stop + close
                if rest:
                    res.append(("> " if o.startswith("> ") else "") + rest)
                continue
        res.append(o)
    return res


def signature_like(l):
    """A line set far in that is a signature, an address or a date, not verse: mostly capitals (the book sets names
    and addresses in small capitals), or "(Signed)", or a date."""
    t = l.strip()
    letters = [c for c in t if c.isalpha()]
    caps = sum(c.isupper() for c in letters)
    return bool(letters) and (caps >= 0.6 * len(letters) or t.startswith(("(Signed)", "[Signed]")) or
                              DATELINE.search(t) is not None)


SMALL_WORDS = {"of", "de", "la", "le", "von", "van", "and", "on", "the", "du", "des", "in", "at"}


def small_caps(t):
    """A line in capitals and small capitals, as the readings give it in capitals, in title case: MARY HAMILTON.
    is Mary Hamilton. Initials (J. H. W.), abbreviations with points within (U.S.) and roman numerals stay."""
    def word(m):
        w = m.group(0)
        if len(w) < 2 or re.fullmatch(r"[IVXL]+", w) and len(w) <= 4 and w not in ("LIL", "VIVI"):
            return w
        low = w.lower()
        if low in SMALL_WORDS and m.start() > 0:
            return low
        if low.startswith("mc") and len(low) > 3:
            return "Mc" + low[2:].capitalize()
        return low.capitalize()
    return re.sub(r"(?:(?<=\b[A-Z][’'])|(?<![A-Za-z’'0-9]))[A-ZÀ-Ý]{2,}(?![a-z])", word, t)   # (D’OYLY: D’Oyly)


def split_notes(t):
    """Short notes are set two or three to a line ("2 Suso, … pp. 289 ff. 3 Ibid., p. 291."): split a note where the
    next figure in order follows the end of a sentence."""
    m = re.match(r"\[(\d+)\] ", t)
    if not m:
        return [t]
    n, out = int(m.group(1)), []
    while True:
        nxt = re.search(rf"(?<=[.)’”])\s+{n + 1} (?=[A-Z‘“])", t)
        if not nxt:
            return out + [t]
        out.append(t[:nxt.start()])
        n += 1
        t = f"[{n}] " + t[nxt.end():]


def main():
    pages = text.load()
    g = geometry(pages)
    words = unbroken_words(pages)
    hand = hand_pages()
    structure = {}
    for p, first, n, blocks in STRUCTURE:
        structure.setdefault(p, []).append((first, n, blocks))
    out = []
    cur = None      # the open block: [kind, text]
    ended = False   # the last body line ended a paragraph short of the right edge

    pending = []    # figures to set after the paragraph that runs on past them
    notes = margin_notes()
    placed = 0
    carried = []      # marginal references on a page with no text

    def flush():
        nonlocal cur
        if cur:
            k, t = cur
            if k == "note":
                out.extend(split_notes(t))
            else:
                out.append({"body": "", "small": "> ", "cont": "+ ", "smallcont": "> + "}[k] + t)
        cur = None

    for p in range(FIRST, LAST + 1):
        scale(p)
        if p in SKIP or p not in pages:
            continue
        out.append(f"\n<!-- Page {p} -->\n")
        lines = pages[p].split("\n")
        for (q, read), printed in {**NOTE_MARKS, **LINE_STARTS}.items():
            if q == p:
                hit = [j for j, l in enumerate(lines) if l.lstrip().startswith(read)]
                if len(hit) != 1:
                    sys.exit(f"NOTE_MARKS: page {p}: {read!r} begins {len(hit)} lines")
                lines[hit[0]] = lines[hit[0]].replace(read, printed, 1)
        lines = same_row(p, lines, g)
        taken, at = set(), {}
        for first, n, blocks in structure.get(p, []):
            taken.update(range(first, first + n))
            at[first] = blocks
        for a, b in HAND_LINES.get(p, []):
            b = len(lines) if b is None else b
            taken.update(range(a, b))
            at.setdefault(a, []).append(f"{{hand {a}}}")
        rows = classify(p, lines, g, taken)
        # each marginal note at the line of text it is set level with: the line whose top is nearest the note's
        beside = {}
        text_rows = [i for i in rows if rows[i][0] != "note" and rows[i][2]]
        if carried and text_rows:
            beside[min(text_rows)] = carried[:]
            carried.clear()
        for top, t in notes.get(p, []):
            text_rows = [i for i in rows if rows[i][0] != "note" and rows[i][2]]
            if not text_rows:            # a page all heading (a Part's title): beside the next page's first line
                carried.append(t)
                continue
            i = min(text_rows, key=lambda i: abs(rows[i][2][1] - top))
            # a note nearly always stands at a paragraph's first line: one within a line of its top is preferred
            near = [j for j in text_rows if abs(rows[j][2][1] - top) <= 75 and rows[j][3] > INDENT]
            if near and rows[i][3] <= INDENT:
                i = min(near, key=lambda j: abs(rows[j][2][1] - top))
            at_line = [w for (q, n), w in MARGIN_AT.items() if q == p and t.startswith(n)]
            if at_line:
                i = next(j for j in rows if rows[j][1].lstrip("+ ").startswith(at_line[0]))
            beside.setdefault(i, []).append(t)
        placed += sum(len(v) for v in beside.values())
        first_on_page = True
        for i in range(len(lines)):          # in printed order, so a heading falls where it stood
            figures = [b for b in at.get(i, []) if b.startswith("{figure")]
            pending.extend(figures)            # a figure waits for the end of the paragraph it interrupts
            blocks = [b for b in at.get(i, []) if b not in figures]
            if blocks:
                flush()
                out.extend(pending)
                pending.clear()
                ended = False
                for b in blocks:
                    m = re.fullmatch(r"\{hand (\d+)\}", b)
                    if m and not hand.get((p, int(m.group(1)))):
                        sys.exit(f"hand.md has no passage for page {p}, line {m.group(1)}")
                    out.extend(hand[p, int(m.group(1))] if m else [b])
                first_on_page = False
            if i not in rows:
                continue
            kind, l, x, ind, ends = rows[i]
            if i in beside:
                mark = "".join(f"{NOTE_OPEN}{t}{NOTE_CLOSE}" for t in beside[i])
                if cur and cur[1].endswith("-") and " " in l:   # a word broken at the line end stays whole
                    w, rest = l.split(" ", 1)
                    l = f"{w} {mark}{rest}"
                else:
                    l = mark + l
            missing = [n for n, nxt in vision_sections(p) if kind != "note" and same_start(l, nxt)
                       and not SECTION_NUMBER.fullmatch(lines[i - 1].strip() if i else "")]
            if missing:
                flush()
                out.append("{section} " + missing[0])
                ended = True
                first_on_page = False
                ind = INDENT + 1
                rows[i] = (kind, l, x, ind, ends)
            if kind != "note" and SECTION_NUMBER.fullmatch(l.strip()):
                flush()                    # a section's number, set on a line of its own above it
                nxt = next((m for m in lines[i + 1:] if m.strip()), "")
                seen = [n for n, v in vision_sections(p) if same_start(nxt, v)]     # Vision reads the figures better
                out.append("{section} " + (seen[0] if seen else l.strip()[:-1].strip().translate(LOOKALIKE).lstrip("0")))
                ended = True
                first_on_page = False
                continue
            if re.fullmatch(r"[*\s]+", l):
                flush()
                out.append("{break}")
                continue
            if kind == "note":
                if any(p == q and l.startswith(w) for q, w in NOTE_GOES_ON):
                    l = re.sub(r"^\S+ ", "“", l) if l[0].isdigit() else l
                if not NOTE_START.match(l) and re.match(r"[”“’‘] ?\[", l) and \
                        (not cur or cur[0] != "note" or re.search(r"[.?!:”’)\]]$", cur[1].rstrip())):
                    l = "^ " + l.lstrip("”“’‘ ")          # a note's mark read as a quotation mark
                if NOTE_START.match(l) and (ind > 20 or not (cur and cur[0] == "note")
                                            or re.match(r"\S{1,2} ?\[", l) and re.search(r"[.?!:”’)\]]$", cur[1].rstrip())) \
                        and not any(p == q and l.startswith(w) for q, w in NOT_A_NOTE):
                    flush()
                    m = NOTE_START.match(l)
                    rest = l[m.end():]
                    rest = {"”": "“", "’": "‘"}.get(rest[:1], rest[:1]) + rest[1:]   # an opening quote read as closing
                    cur = ["note", f"[{m.group(0).strip()}] {rest}"]
                elif (cur and cur[0] == "note" and (re.match(r"[a-z]", l.strip())
                                                     or not re.search(r"[.?!:;”’)\]—]$", cur[1].rstrip()))):
                    cur[1] = join_lines(cur[1], l, words)     # a sentence runs on: the indent the reading gave misleads
                elif cur and cur[0] == "note" and ind > VERSE_INDENT:
                    # verse in a note: each line after a line separator and a bar, as "| " in the text
                    cur[1] = cur[1].rstrip() + NOTE_LINE + "| " + l.strip()
                elif cur and cur[0] == "note" and cur[1].rsplit(NOTE_LINE, 1)[-1].startswith("| "):
                    cur[1] = cur[1].rstrip() + NOTE_LINE + l.strip()        # the prose again after the verse
                elif cur and cur[0] == "note" and ind > 20 and not any(p == q and l.startswith(w) for q, w in NOTE_RUN_ON):
                    cur[1] = cur[1].rstrip() + NOTE_LINE + l.strip()        # a new paragraph within the note
                elif cur and cur[0] == "note":
                    cur[1] = join_lines(cur[1], l, words)
                else:
                    flush()
                    cur = ["note", "[+] " + l]
                continue
            if kind == "verse" and signature_like(l) and not re.match(r"[a-z]", l.strip()):
                flush()
                out.append("{signature} " + small_caps(l.strip()))
                first_on_page = False
                continue
            if kind == "verse" and p not in VERSE_PAGES:
                # a line set in that is not verse: a centred heading or label when it is short and stands alone;
                # otherwise prose, which the indent of a hanging line or a skewed scan made look like verse
                t = l.strip()
                runs_on = cur and cur[0] != "note" and (re.match(r"[a-z]", t) or
                                                        not re.search(r"[.?!:;”’)\]—]$", cur[1].rstrip()))
                if len(t) < 64 and not runs_on:
                    flush()
                    out.append("{center} " + t)
                    first_on_page = False
                    continue
                kind = "small" if cur and cur[0] in ("small", "smallcont") else "body"
                ind = 0 if runs_on else INDENT + 1
            if kind == "verse":
                flush()
                if re.match(r"[a-z]", l) and out and out[-1].startswith("| "):      # a turnover
                    out[-1] += " " + l.strip()
                else:
                    if any(p == q and l.strip().startswith(w) for q, w in STANZA_BEFORE):
                        out.append("|")                                     # a stanza ends
                    em = "\u2003" if any(p == q and l.strip().startswith(w) for q, w in VERSE_SET_IN) else ""
                    out.append("| " + em + l.strip())
                first_on_page = False
                continue
            # a line beginning in lower case carries on its paragraph, whatever its box says
            starts = (ind > INDENT or ended or any(p == q and l.startswith(w) for q, w in NEW_PARAGRAPH)) and \
                not re.match(r"[a-z]", l) and not any(p == q and l.startswith(w) for q, w in CARRY_ON)
            # in the contents an entry ends at its page reference, which stands at the right edge
            ended = ends or (p in text.SYNOPSIS and re.search(r"\. \. \. [\dlxvi–]+$", l.rstrip()))
            block = "small" if kind == "small" and p not in text.SYNOPSIS else "body"
            if cur and cur[0] != "note" and re.match(r"[a-z]", l):     # a lower-case line carries on the open block
                block = "small" if cur[0] in ("small", "smallcont") else "body"
            if cur and cur[0] in ("body", "cont") and block == "body" and not starts:
                cur[1] = join_lines(cur[1], l, words)
            elif cur and cur[0] in ("small", "smallcont") and block == "small" and not starts:
                cur[1] = join_lines(cur[1], l, words)
            else:
                prev = next((o for o in reversed(out) if o.strip() and "<!--" not in o and not re.match(r"\[\S+\] ", o)), "")
                cont = first_on_page and not starts and prev and not prev.startswith(("#", "{", "|"))
                flush()
                if not cont:
                    out.extend(pending)
                    pending.clear()
                if block == "body":
                    cur = ["cont" if cont else "body", l]
                else:
                    cur = ["smallcont" if cont else "small", l]
            first_on_page = False
        flush()
        if p in AFTER_PAGE:
            out.extend(hand[p, 999])
    flush()
    out.extend(pending)
    out = rejoin_centred(out)          # (the book has no signatures to set apart)
    out = run_in_numbers(out)
    OUT.write_text("\n".join(out).lstrip() + "\n", encoding="utf-8")
    HYPHENS.write_text("# Hyphens kept at a line end\n\nBy scripts/layout.py: check each on the scan; a word to join goes in "
                       "JOIN.\n\n" + "".join(f"- {w}\n" for w in sorted(set(KEPT))), encoding="utf-8")
    total = sum(len(v) for q, v in notes.items() if FIRST <= q <= LAST and q not in SKIP)
    if placed != total:
        sys.exit(f"{placed} of {total} marginal notes placed")
    print(OUT.relative_to(ROOT), sum(1 for o in out if o and not o.startswith(("<!--", "\n"))), "blocks;", placed,
          "marginal notes")


if __name__ == "__main__":
    main()
