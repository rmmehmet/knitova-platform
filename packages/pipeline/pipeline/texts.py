"""Messages of the pipeline, in each language."""

from dataclasses import dataclass
from enum import StrEnum

from handoff.texts import Language
from machine_engine.shima_trial import Unsupported


class Problem(StrEnum):
    """Reasons why no pattern can be built."""

    BODY_COLOR_WITH_MOTIF = "body_color_with_motif"
    COLORS_OR_MOTIF = "colors_or_motif"
    COLOR_MISSING = "color_missing"
    CROWN_TOO_NARROW = "crown_too_narrow"
    DUPLICATE_COLOR = "duplicate_color"
    DUPLICATE_YARN = "duplicate_yarn"
    FILE_UNREADABLE = "file_unreadable"
    GRID_UNUSABLE = "grid_unusable"
    IMAGE_UNUSABLE = "image_unusable"
    LAYERS_WITH_PARTS = "layers_with_parts"
    MOTIF_TOO_LARGE = "motif_too_large"
    NOT_TOML = "not_toml"
    NOT_UTF8 = "not_utf8"
    OUTPUT_EXISTS = "output_exists"
    OUTPUT_FAILED = "output_failed"
    SEAMLESS_WITH_SEAM = "seamless_with_seam"
    TOO_LARGE = "too_large"
    TOO_SMALL = "too_small"
    TURN_UP_TOO_LONG = "turn_up_too_long"
    YARNS_UNUSABLE = "yarns_unusable"


class SettingsError(Exception):
    """A problem the user can fix."""

    def __init__(self, problem: Problem, **values: object) -> None:
        super().__init__(problem.value)
        self.problem = problem
        self.values = values

    def text(self, language: Language) -> str:
        return COMMAND_TEXTS[language].problems[self.problem].format(**self.values)


@dataclass(frozen=True)
class CommandTexts:
    color_name: str
    size: str
    difference: str
    height_difference: str
    leftover: str
    written: str
    wrong_settings: str
    not_written: str
    missing: str
    unknown: str
    invalid: str
    expected: str
    trial_warning: str
    trial_refused: str
    trial_reasons: dict[Unsupported, str]
    problems: dict[Problem, str]


COMMAND_TEXTS: dict[Language, CommandTexts] = {
    Language.TR: CommandTexts(
        color_name="Renk {number}",
        size="{section}: {stitches} ilmek × {rows} sıra, {width} × {height} mm",
        difference="  İstenen ölçüden fark: en {width} mm, boy {height} mm",
        height_difference="  İstenen ölçüden fark: boy {height} mm",
        leftover="Yarım kalan motif: {stitches} ilmek, {rows} sıra",
        written="Yazıldı: {folder}",
        wrong_settings="Ayar dosyasında düzeltilmesi gerekenler:",
        not_written="Desende hata var, paket yazılmadı:",
        missing="{name}: bu ayar eksik",
        unknown="{name}: böyle bir ayar yok",
        invalid="{name}: geçersiz değer {value}",
        expected="beklenen: {expected}",
        trial_warning=(
            "DENEME DOSYASI: makine programı değildir, KnitPaint'te ve makinede denenmedi. "
            "Başlangıç, atık iplik ve bitiş sıraları yok. Makineye vermeyin; önce KnitPaint'te "
            "açıp teknisyenle kontrol edin."
        ),
        trial_refused="Hiçbir dosya yazılmadı. Makine deneme dosyası üretilemiyor: {reason}",
        trial_reasons={
            Unsupported.JACQUARD: "örnek dosyalar jakarın nasıl yazıldığını göstermiyor.",
            Unsupported.SEVERAL_COLORS: "örnek dosyalar birden fazla rengi göstermiyor.",
            Unsupported.SEAMLESS: "örnek dosyalar dikişsiz örgüyü göstermiyor.",
            Unsupported.SHAPING: "örnek dosyalar ilmek azaltmayı göstermiyor.",
            Unsupported.ODD_WIDTH: "ilmek sayısı çift olmalı. Eni biraz değiştirin.",
        },
        problems={
            Problem.BODY_COLOR_WITH_MOTIF: (
                "Motif varken body.color kullanılamaz; gövdenin renkleri motiften gelir."
            ),
            Problem.COLORS_OR_MOTIF: "[[colors]] veya [motif] bölümlerinden yalnızca birini yazın.",
            Problem.COLOR_MISSING: (
                "{section}.color: {number} numaralı renk yok, {available} renk var."
            ),
            Problem.CROWN_TOO_NARROW: "crown: {step}. adımda geriye {stitches} ilmek kalıyor.",
            Problem.DUPLICATE_COLOR: "colors: aynı renk adı iki kez yazılmış.",
            Problem.DUPLICATE_YARN: "Motifin iki ipliği aynı adı taşıyor: {name}.",
            Problem.FILE_UNREADABLE: "Dosya okunamadı: {path}",
            Problem.GRID_UNUSABLE: (
                "motif.grid: her satırda {stitches} ilmek olmalı ve yalnızca 0 ile {last} "
                "arasındaki renk numaraları kullanılmalı."
            ),
            Problem.IMAGE_UNUSABLE: (
                "Resim kullanılamıyor: {path}. PNG veya JPEG olmalı, 20 MB'ı ve 40 milyon "
                "pikseli geçmemeli, saydam alanı olmamalı."
            ),
            Problem.LAYERS_WITH_PARTS: (
                "Çift kat berede ayrı [cuff] veya [[crown]] bölümü henüz desteklenmiyor."
            ),
            Problem.MOTIF_TOO_LARGE: "Ortalanan motif gövdeye sığmıyor.",
            Problem.NOT_TOML: "{path} geçerli bir TOML dosyası değil: {detail}",
            Problem.NOT_UTF8: "{path} UTF-8 olarak kaydedilmemiş.",
            Problem.OUTPUT_EXISTS: "{folder} zaten var. Üzerine yazmak için --overwrite ekleyin.",
            Problem.OUTPUT_FAILED: "Paket yazılamadı: {folder} ({detail})",
            Problem.SEAMLESS_WITH_SEAM: "Dikişsiz berede seam_stitches_per_side 0 olmalı.",
            Problem.TOO_LARGE: (
                "Desen çok büyük: {cells} ilmek. Sınır {limit}. Ölçü ve sıklığı kontrol edin."
            ),
            Problem.TOO_SMALL: "{name}: bu sıklık ve tekrar için çok küçük.",
            Problem.TURN_UP_TOO_LONG: (
                "Kıvrım {rows} sıra, ama {available} sıralık kattan kısa olmalı."
            ),
            Problem.YARNS_UNUSABLE: (
                "Yazılan iplikler motifin renkleriyle artık eşleşmiyor. İplik bilgilerini "
                "kaldırıp yeniden yazın."
            ),
        },
    ),
    Language.EN: CommandTexts(
        color_name="Colour {number}",
        size="{section}: {stitches} stitches × {rows} rows, {width} × {height} mm",
        difference="  Difference from the request: width {width} mm, height {height} mm",
        height_difference="  Difference from the request: height {height} mm",
        leftover="Cut-off motif: {stitches} stitches, {rows} rows",
        written="Written: {folder}",
        wrong_settings="Correct these in the settings file:",
        not_written="The pattern has errors, so no package was written:",
        missing="{name}: this setting is missing",
        unknown="{name}: there is no such setting",
        invalid="{name}: invalid value {value}",
        expected="expected: {expected}",
        trial_warning=(
            "TRIAL FILE: not a machine program, not tested in KnitPaint or on a machine. "
            "Cast-on, waste yarn and bind-off are missing. Do not send it to a machine; open it "
            "in KnitPaint first and check it with a technician."
        ),
        trial_refused="No file was written. A machine trial file is not possible: {reason}",
        trial_reasons={
            Unsupported.JACQUARD: "the sample files do not show how jacquard is written.",
            Unsupported.SEVERAL_COLORS: "the sample files do not show several colours.",
            Unsupported.SEAMLESS: "the sample files do not show seamless knitting.",
            Unsupported.SHAPING: "the sample files do not show shaping.",
            Unsupported.ODD_WIDTH: "the number of stitches must be even. Change the width a little.",
        },
        problems={
            Problem.BODY_COLOR_WITH_MOTIF: (
                "body.color cannot be used with a motif; the motif sets the colours of the body."
            ),
            Problem.COLORS_OR_MOTIF: "Use either [[colors]] or [motif], not both or neither.",
            Problem.COLOR_MISSING: (
                "{section}.color: there is no colour {number}; colours available: {available}."
            ),
            Problem.CROWN_TOO_NARROW: "crown: step {step} leaves {stitches} stitches.",
            Problem.DUPLICATE_COLOR: "colors: the same colour name is used twice.",
            Problem.DUPLICATE_YARN: "Two yarns of the motif have the same name: {name}.",
            Problem.FILE_UNREADABLE: "The file cannot be read: {path}",
            Problem.GRID_UNUSABLE: (
                "motif.grid: every row must have {stitches} stitches and use only the colour "
                "numbers 0 to {last}."
            ),
            Problem.IMAGE_UNUSABLE: (
                "The image cannot be used: {path}. It must be PNG or JPEG, at most 20 MB and "
                "40 million pixels, without transparent areas."
            ),
            Problem.LAYERS_WITH_PARTS: (
                "A separate [cuff] or [[crown]] is not supported yet with two layers."
            ),
            Problem.MOTIF_TOO_LARGE: "The centred motif does not fit in the body.",
            Problem.NOT_TOML: "{path} is not a valid TOML file: {detail}",
            Problem.NOT_UTF8: "{path} is not saved as UTF-8.",
            Problem.OUTPUT_EXISTS: "{folder} already exists. Add --overwrite to replace it.",
            Problem.OUTPUT_FAILED: "The package cannot be written: {folder} ({detail})",
            Problem.SEAMLESS_WITH_SEAM: ("seam_stitches_per_side must be 0 for a seamless beanie."),
            Problem.TOO_LARGE: (
                "The pattern is too large: {cells} stitches. The limit is {limit}. "
                "Check the size and gauge."
            ),
            Problem.TOO_SMALL: "{name}: too small for this gauge and repeat.",
            Problem.TURN_UP_TOO_LONG: (
                "The turn-up has {rows} rows, but must be shorter than the layer "
                "of {available} rows."
            ),
            Problem.YARNS_UNUSABLE: (
                "The stated yarns no longer match the colours of the motif. Remove the yarn "
                "details and enter them again."
            ),
        },
    ),
}
