"""Corrections to the reconciled text (proofreading/reconciled.md), each checked on the scan.

PROOFREADING: (PDF page, text as reconciled, text as printed). Each old text must occur exactly once on its page,
and a correction must keep the page's count of lines: the lines' geometry, the headings (layout.STRUCTURE) and the
hand-set lines are found by their place on the page. A line to drop becomes empty; a signature or date set at the right
of a line stays on it (layout.split_signatures sets it on a line of its own).

These are words every reading got wrong the same way, so the vote could not see them, and the book's obvious
misprints (listed in proofreading/book-errors.md and in the note on the text).
"""

PROOFREADING = [
    # the book's misprints
    # words every reading got wrong
    (62, "* \\ Merkmal \\", "* [Merkmal.]"),
    (69, "^ [In A: outside.\n", "^ [In A: outside.]\n"),
    (69, "• lregt gans ausser", "• [liegt ganz ausser"),
    (104, "1 [Reck?.]", "1 [Recht.] 2 [Reading, with 4th edition, diesem for diesen.]"),     # (a line the readings lost)
    (148, "added in 3rd edition.]", "added in 3rd edition.] 4 [Reading, with Erdmann, Vorstellungen for Vorstellung.] "
                                   "5 [Gegenstände.]"),     # (two notes set beside this one, which the readings lost)
    (157, "^ [die mir jetst vor Sinnen schweben.] * [dieses",
     "^ [die mir jetzt vor Sinnen schweben.] 2 [Begriff.] 3 [dieses"),
    (161, "[Formen.]", "1 [Formen.] 2 [gedankenlose Anschauung.]"),
    (161, "• [Reading, with Erdmann, oben for eben.]", "3 [Reading, with Erdmann, oben for eben.] 4 [enthalten.]"),
    (190, "1 (Reading, with Vaihinger, das Ich, das denkt for das Ich, der ich denke.)",
     "1 [Reading, with Vaihinger, das Ich, das denkt for das Ich, der ich denke.] 2 [denkend.] 3 [gedachtes.]"),
    (218, "1 [rein.]", "1 [rein.] 2 [Reading, with Vaihinger, von einem for vom.]"),
    (218, "& [Reading, with Vaihinger, von einem for vom.]", "3 [Reading, with Grillo, keinen for reinen.]"),
    (218, "• [Reading, with Vaihinger, Einheit die objektive Realitäl", "4 [Reading, with Vaihinger, Einheit die objektive Realität"),
    (218, "Einheit ihrer Begriffe objektive Realitdt ^", "Einheit ihrer Begriffe objektive Realität.]"),
    (222, "added in B.\n• der form nach.", "added in B.]\n2 [der Form nach.]"),
    (228, "* \\ ein Moment? ^\n\\ augenblicklich.]", "3 [ein Moment.]\n4 [augenblicklich.]"),
    (237, "[das Wandelbare.\n• eine Art.]", "[das Wandelbare.]\n5 [eine Art.]"),
    (241, "[ausdrücken.]\n“[auf das eigentliche Beharrliche und Radikale.]\n• [Veranderung.]",
     "2 [ausdrücken.]\n3 [auf das eigentliche Beharrliche und Radikale.]\n4 [Veränderung.] 5 [sich verändert.] 6 [wechselt.]"),
    (243, "1 [Zrzeugung. | 2 (The first", "1 [Erzeugung.] 2 [The first"),
    (244, "^ [beseichnen.]", "^ [bezeichnen.]"),
    (246, "• Teimertiner verheitin\n1, embirisch.\n“[eine Wirklichkeit.]\n* [Reading",
     "1 [Omitting, with Mellin,\nempirisch.] 2 [eine Wirklichkeit.]\n3 [einer Begebenheit.]\n4 [Reading"),
    (250, "stelle ich for stellt sich ^\n* \\ erkenne ^ * \\ erkennen ^",
     "stelle ich for stellt sich.]\n2 [erkenne.] 3 [erkennen.]"),
    (341, "• Siufenleiter.]\n8 [Vorstellung. l\n6 [Erkenninis.)\n[Anschauung.] “(Begrif.]",
     "1 [Stufenleiter.] 2 [Vorstellung.] 3 [Perception.] 4 [Empfindung.]\n"
     "5 [Erkenntnis.] 6 [Anschauung.] 7 [Begriff.] 8 [Notio.] 9 [Idee.]\n\n"),
    (389, "* [Reading Bedingung for Bedingungen. ^ [[im Inhalte.]", "2 [Reading Bedingung for Bedingungen.] 3 [im Inhalte.]"),
    (400, "“[für sich klar ist.]", "1 [für sich klar ist.]"),
    (422, "\\ der Nomothetik ^", "1 [der Nomothetik.]"),
    (422, "* \\ Momente \\", "2 [Momente.]"),
    (487, "“[beharrliches Bild.]", "1 [beharrliches Bild.] 2 [Kunstteile.]"),
    (488, "1 ^ Zusammennehmung ^", "1 [Zusammennehmung.]"),
    (521, "1 [besonderen. } 4 (Reading, with Hartenatein, diecadler for diectbe.)",
     "1 [besonderen.] 2 [Reading, with Hartenstein, dieselben for dieselbe.] 3 [in einem Inbegriffe.] 4 [Inbegriff.]"),
    (660, "^ \\ nur aufs Moralischei \\\n\\ sinnlicheni \\", "1 [nur aufs Moralische.]\n2 [sinnlichen.]"),
    (67, "3 [“IV” added in B.]", "3 [“IV” added in B.] 4 [nachher added in B.]"),
    (345, "1 [kongruterender. | 3 (in den Sinnen.]", "1 [kongruierender.] 2 [in den Sinnen.]"),
    (610, "1 [als wodurch \\ * \\ Dasein ^", "1 [als wodurch.] 2 [Dasein.]"),
    (610, "* [Reading, with Erdmann, in dem for indem.]", "3 [Reading, with Erdmann, in dem for indem.] 4 [Reading, with Erdmann, dadurch for darauf.]"),
    (614, "^ [einen wahren Gegenstand.] ^ [Erklärung.]", "2 [einen wahren Gegenstand.] 3 [Erklärung.]"),
    (614, "sense of definition.]", "sense of definition.] 5 [Erklärungen.]"),
    (12, "In the ^ four", "In the “four"),
    (103, "? [§ 8” and “I” added in B.]", "1 [“§ 8” and “I” added in B.]"),
    (108, "2 [werke.] 3 [eine Sache an sich ^ * [seizen.]", "2 [wirke.] 3 [eine Sache an sich.] 4 [setzen.]"),
    (108, "^ [Reading, with Kehrbach, seiner", "5 [Reading, with Kehrbach, seiner"),
    (116, "more ^ or less", "more or less"),
    (149, "3 [Reading, with Erdmann, Erfahrung for Erfahrungen.]", "3 [Reading, with Erdmann, Erfahrung for Erfahrungen.] 4 [Entwicklung.]"),
    (208, "als for einer jeden Kategorie, als. \\", "als for einer jeden Kategorie, als.]"),
    (208, "* { Zeitinbegriff", "4 [Zeitinbegriff.]"),
    (257, "“[vermittelst.]", "2 [vermittelst.]"),
    (313, "^ [Grille.]", "1 [Grille.]"),
    (208, "^ [Ursache.] ª [Kausalitä.]", "1 [Ursache.] 2 [Kausalität.]"),
    (499, "a [blosse.]", "2 [blosse.] 3 [bloss.]"),
    (574, "one ® another", "one another"),
    (574, "1 [Reading, with Wille, ihm for ihngi, \\", "1 [Reading, with Wille, ihm for ihnen.]"),
    (574, "* [Aggregation ^", "2 [Aggregation.]"),
    (627, "apodeictic certainty. ^", "apodeictic certainty. I"),
    (647, "^ [Reading, with Hartenstein, reine for keuie ^", "1 [Reading, with Hartenstein, reine for keine.]"),
    (676, "‘belief ^ refers", "‘belief’ refers"),
    (686, "^ [Kritik.] ^ [das Tun und Lassen.]", "1 [Kritik.] 2 [das Tun und Lassen.]"),
    (686, "^ [Reading, with the 4th edition, in eigenen", "3 [Reading, with the 4th edition, in eigenen"),
    (700, "see ^ think’", "see ‘I think’"),
    (77, "” [End of the new sections added in B.] 2 (Heading", "1 [End of the new sections added in B.] 2 [Heading"),
]


CORRECTIONS_1927 = []      # (the Enneads' name for a later printing's corrections: none here)


# Dates in italic the readings garbled (9th as "2th" or "gtA", 10th as "loth"), each read on the scan: on its page,
# every occurrence of the old text becomes the new
DATES_ON_PAGE = []
