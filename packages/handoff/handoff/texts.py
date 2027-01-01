"""Words used on the technical sheet and preview, in each language."""

from dataclasses import dataclass
from enum import StrEnum

from knit_engine.gauge import ValueSource
from knit_engine.pattern import Construction
from knit_engine.section import SectionKind
from knit_engine.structure import JacquardBack
from knit_engine.validation import CheckCode, Severity


class Language(StrEnum):
    TR = "tr"
    EN = "en"


@dataclass(frozen=True)
class CheckText:
    """A check's name, the problem it finds, and what to do about it."""

    name: str
    problem: str
    advice: str


@dataclass(frozen=True)
class Texts:
    decimal_mark: str
    notice: str
    construction: str
    seam: str
    total_rows: str
    layers: str
    one_layer: str
    two_layers: str
    bottom_edge: str
    from_fabric_start: str
    turn_up: str
    rows: str
    none: str
    crown_closing: str
    darts: str
    gathered: str
    closing_seam: str
    not_stated: str
    machine: str
    machine_as_entered: str
    machine_details: str
    fold_line: str
    drawn_open: str
    sections: str
    section_columns: tuple[str, ...]
    yarns: str
    yarn_columns: tuple[str, ...]
    problems: str
    no_problems: str
    not_checked: str
    not_checked_note: str
    row: str
    stitch: str
    places: str
    more_places: str
    plain: str
    rib: str
    jacquard: str
    constructions: dict[Construction, str]
    section_names: dict[SectionKind, str]
    jacquard_backs: dict[JacquardBack, str]
    sources: dict[ValueSource, str]
    severities: dict[Severity, str]
    checks: dict[CheckCode, CheckText]


TEXTS: dict[Language, Texts] = {
    Language.TR: Texts(
        decimal_mark=",",
        notice="Teknisyen kontrolü gerekir – makine programı değildir.",
        construction="Yapım",
        seam="Dikiş payı (her kenarda, ızgaraya dahil değil)",
        total_rows="Toplam sıra",
        layers="Kat",
        one_layer="tek",
        two_layers="çift",
        bottom_edge="Alt kenar (kat yeri)",
        from_fabric_start="kumaşın başından {length}",
        turn_up="Kıvrım",
        rows="sıra",
        none="yok",
        crown_closing="Tepe kapatma",
        darts="{count} pens, {height} mm",
        gathered="büzgü",
        closing_seam="dikiş",
        not_stated="belirtilmedi",
        machine="Makine",
        machine_as_entered="Makine, firmanın girdiği bilgiyle",
        machine_details="incelik: {gauge}, iğne: {needles}, mekik: {carriers}",
        fold_line="Kıvrım yeri",
        drawn_open="Kumaş, katlanmamış açık haliyle çizilmiştir.",
        sections="Bölümler (örgü sırasıyla)",
        section_columns=(
            "Bölüm",
            "Yapı",
            "İlmek × Sıra",
            "10 cm'de ilmek × sıra",
            "Sıklığın kaynağı",
            "Hesaplanan en × boy (mm)",
            "Genişlik değişimi",
        ),
        yarns="İplikler",
        yarn_columns=("Renk", "Ad", "Ekran rengi", "İplik kodu", "İlmek sayısı"),
        problems="Uyarılar",
        no_problems="Yapılan kontrollerde sorun bulunmadı.",
        not_checked="Kontrol edilmedi",
        not_checked_note="Bu konularda sorun olmadığı söylenemez.",
        row="sıra",
        stitch="ilmek",
        places="yer",
        more_places="ve {count} yer daha",
        plain="Düz",
        rib="Lastik {knit}×{purl}",
        jacquard="Jakar, {back}",
        constructions={
            Construction.FLAT_SEAMED: "Düz örülüp dikilen",
            Construction.SEAMLESS: "Dikişsiz",
        },
        section_names={
            SectionKind.CUFF: "Lastik",
            SectionKind.BODY: "Gövde",
            SectionKind.CROWN: "Tepe",
        },
        jacquard_backs={
            JacquardBack.FLOATS: "arkada iplik atlamalı",
            JacquardBack.KNITTED: "arkası örgülü",
        },
        sources={
            ValueSource.ESTIMATED: "Tahmin",
            ValueSource.DEFAULT: "Varsayılan",
            ValueSource.USER_CONFIRMED: "Kullanıcı onaylı",
        },
        severities={Severity.ERROR: "Hata", Severity.WARNING: "Uyarı"},
        checks={
            CheckCode.TOO_MANY_COLORS: CheckText(
                "Sıradaki renk sayısı",
                "Bazı sıralarda sınırdan fazla renk var.",
                "Bu sıralarda renk azaltın veya makine izin veriyorsa sınırı yükseltin.",
            ),
            CheckCode.COLORS_NEED_JACQUARD: CheckText(
                "Jakar gerektiren renkler",
                "Jakar olmayan bir bölümde aynı sırada birden çok renk var.",
                "Her sırada tek renk kullanın veya yapıyı jakara çevirin.",
            ),
            CheckCode.FLOAT_TOO_LONG: CheckText(
                "İplik atlaması",
                "Bazı iplikler arkada sınırdan uzun atlıyor.",
                "Araya eksik renkten ilmek ekleyin veya arkası örgülü jakar kullanın.",
            ),
            CheckCode.ISOLATED_STITCH: CheckText(
                "Tek kalan ilmek",
                "Bazı ilmeklerin yanında aynı renkten ilmek yok.",
                "Desenin parçası mı, resimden gelen bir leke mi kontrol edin.",
            ),
            CheckCode.RIB_REPEAT: CheckText(
                "Lastik tekrarı",
                "İlmek sayısı lastik tekrarının tam katı değil.",
                "Kenar ilmekleri bilerek eklenmediyse tam katını kullanın.",
            ),
            CheckCode.GAUGE_NOT_CONFIRMED: CheckText(
                "Örgü sıklığı onayı",
                "Örgü sıklığı onaylanmamış, bitmiş ölçü yanlış olabilir.",
                "Dinlenmiş bir örnek parçayı ölçüp sıklığı onaylayın.",
            ),
            CheckCode.TOO_MANY_STITCHES: CheckText(
                "İğne sayısı",
                "İlmekler seçilen makinenin iğnelerine sığmıyor.",
                "Kumaşı daraltın veya iğnesi daha çok bir makine seçin. Dikiş payı da sayılır.",
            ),
            CheckCode.NEEDS_BOTH_BEDS: CheckText(
                "İki iğne yatağı",
                "İlmekler tek iğne yatağına sığmıyor.",
                "İlmeklerin iki yatağa dağıtılıp dağıtılamayacağını teknisyene sorun.",
            ),
            CheckCode.TOO_MANY_YARNS: CheckText(
                "Mekik sayısı",
                "Desendeki renk sayısı seçilen makinenin mekik sayısından fazla.",
                "Renk azaltın veya mekiği daha çok bir makine seçin.",
            ),
            CheckCode.MACHINE_LIMITS: CheckText(
                "Diğer makine sınırları",
                "Desen makinenin sınırlarını aşıyor.",
                "Makineyi teknisyenle birlikte kontrol edin.",
            ),
        },
    ),
    Language.EN: Texts(
        decimal_mark=".",
        notice="Requires technician review – not a machine program.",
        construction="Construction",
        seam="Seam stitches (each side, not in the grid)",
        total_rows="Total rows",
        layers="Layers",
        one_layer="one",
        two_layers="two",
        bottom_edge="Bottom edge (fold)",
        from_fabric_start="{length} from the start of the fabric",
        turn_up="Turn-up",
        rows="rows",
        none="none",
        crown_closing="Crown closing",
        darts="{count} darts, {height} mm",
        gathered="gathered",
        closing_seam="seam",
        not_stated="not stated",
        machine="Machine",
        machine_as_entered="Machine, as entered by the company",
        machine_details="gauge: {gauge}, needles: {needles}, yarn carriers: {carriers}",
        fold_line="Fold line",
        drawn_open="The fabric is drawn open, before folding.",
        sections="Sections (in knitting order)",
        section_columns=(
            "Section",
            "Structure",
            "Stitches × Rows",
            "Stitches × rows per 10 cm",
            "Gauge source",
            "Calculated width × height (mm)",
            "Width change",
        ),
        yarns="Yarns",
        yarn_columns=("Colour", "Name", "Screen colour", "Yarn reference", "Stitches"),
        problems="Warnings",
        no_problems="The checks that ran found no problems.",
        not_checked="Not checked",
        not_checked_note="These may still have problems.",
        row="row",
        stitch="stitches",
        places="places",
        more_places="and {count} more places",
        plain="Plain",
        rib="Rib {knit}×{purl}",
        jacquard="Jacquard, {back}",
        constructions={
            Construction.FLAT_SEAMED: "Flat-knitted with a seam",
            Construction.SEAMLESS: "Seamless",
        },
        section_names={
            SectionKind.CUFF: "Cuff",
            SectionKind.BODY: "Body",
            SectionKind.CROWN: "Crown",
        },
        jacquard_backs={
            JacquardBack.FLOATS: "floating back",
            JacquardBack.KNITTED: "knitted back",
        },
        sources={
            ValueSource.ESTIMATED: "Estimated",
            ValueSource.DEFAULT: "Default",
            ValueSource.USER_CONFIRMED: "User confirmed",
        },
        severities={Severity.ERROR: "Error", Severity.WARNING: "Warning"},
        checks={
            CheckCode.TOO_MANY_COLORS: CheckText(
                "Colours per row",
                "Some rows use more colours than the limit.",
                "Use fewer colours in these rows, or raise the limit if the machine allows it.",
            ),
            CheckCode.COLORS_NEED_JACQUARD: CheckText(
                "Colours that need jacquard",
                "A section that is not jacquard has several colours in one row.",
                "Use one colour per row, or change the structure to jacquard.",
            ),
            CheckCode.FLOAT_TOO_LONG: CheckText(
                "Float length",
                "Some yarns float behind more stitches than the limit.",
                "Add stitches of the missing colour, or use a knitted jacquard back.",
            ),
            CheckCode.ISOLATED_STITCH: CheckText(
                "Isolated stitches",
                "Some stitches have no neighbour of the same colour.",
                "Check whether they are part of the design or noise from the image.",
            ),
            CheckCode.RIB_REPEAT: CheckText(
                "Rib repeat",
                "The stitch count is not a multiple of the rib repeat.",
                "Use a multiple, unless the extra edge stitches are intended.",
            ),
            CheckCode.GAUGE_NOT_CONFIRMED: CheckText(
                "Gauge confirmation",
                "The gauge is not confirmed, so the finished size may be wrong.",
                "Measure a relaxed swatch and confirm the gauge.",
            ),
            CheckCode.TOO_MANY_STITCHES: CheckText(
                "Needles",
                "The stitches do not fit on the needles of the chosen machine.",
                "Make the fabric narrower, or choose a machine with more needles. "
                "Seam stitches count too.",
            ),
            CheckCode.NEEDS_BOTH_BEDS: CheckText(
                "Both needle beds",
                "The stitches do not fit on one needle bed.",
                "Ask a technician whether they can be spread over both beds.",
            ),
            CheckCode.TOO_MANY_YARNS: CheckText(
                "Yarn carriers",
                "The pattern has more colours than the chosen machine has yarn carriers.",
                "Use fewer colours, or choose a machine with more yarn carriers.",
            ),
            CheckCode.MACHINE_LIMITS: CheckText(
                "Other machine limits",
                "The pattern exceeds the limits of the machine.",
                "Check the machine with a technician.",
            ),
        },
    ),
}
