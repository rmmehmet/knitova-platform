/** A file name made of plain letters. */
export const slugFor = (name: string) =>
  name
    .toLocaleLowerCase("en")
    .replaceAll("ı", "i")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "") || "design";
