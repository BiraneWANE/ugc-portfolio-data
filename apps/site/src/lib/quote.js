/**
 * Calcule un devis à partir de la grille de prix (src/data/pricing.json).
 * Fonction pure : même entrée, même sortie. Utilisée par le calculateur du site
 * et, plus tard, par le service qui génère les devis PDF.
 *
 * @param {object} pricing  la grille de prix
 * @param {{format: string, quantity: number, options?: string[], onQuote?: string[]}} selection
 * @returns {{total: number, lines: {label: string, amount: number}[], onQuote: string[]}}
 */
export function computeQuote(pricing, selection) {
  const format = pricing.formats.find((f) => f.id === selection.format);
  if (!format) throw new Error(`Format inconnu : ${selection.format}`);
  const quantity = selection.quantity === pricing.packSize ? pricing.packSize : 1;
  const isPack = quantity === pricing.packSize;

  const lines = [];
  const base = isPack
    ? Math.round(format.price * quantity * (1 - pricing.packDiscount))
    : format.price;
  lines.push({
    label: isPack ? `Pack de ${quantity} vidéos ${format.label.toLowerCase()}` : `1 vidéo ${format.label.toLowerCase()}`,
    amount: base,
  });

  for (const id of selection.options ?? []) {
    const option = pricing.options.find((o) => o.id === id);
    if (!option) throw new Error(`Option inconnue : ${id}`);
    const amount = format.ads && option.adsPrice ? option.adsPrice : option.price;
    lines.push({ label: option.label, amount });
  }

  const onQuote = (selection.onQuote ?? []).map((id) => {
    const item = pricing.onQuote.find((o) => o.id === id);
    if (!item) throw new Error(`Élément sur devis inconnu : ${id}`);
    // « Enfants à l'image : prix à discuter… » : le libellé d'abord, sinon la note seule ne veut rien dire.
    return item.note ? `${item.label} : ${item.note.charAt(0).toLowerCase()}${item.note.slice(1)}` : item.label;
  });

  const total = lines.reduce((sum, line) => sum + line.amount, 0);
  return { total, lines, onQuote };
}

export function formatEuro(amount) {
  return `${amount.toLocaleString('fr-FR')} €`;
}
