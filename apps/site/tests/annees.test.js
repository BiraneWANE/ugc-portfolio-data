import { describe, expect, it } from 'vitest';
import { contientAnnees, remplirAnnees } from '../src/lib/annees.js';

describe("nombre d'années automatique", () => {
  it('calcule les années depuis le début', () => {
    expect(remplirAnnees('{ans depuis 2017} ans', 2026)).toBe('9 ans');
    expect(remplirAnnees('{ans depuis 2017} ans', 2027)).toBe('10 ans');
  });
  it('laisse les textes normaux tels quels', () => {
    expect(remplirAnnees('8 ans', 2026)).toBe('8 ans');
    expect(contientAnnees('8 ans')).toBe(false);
    expect(contientAnnees('{ans depuis 2017} ans')).toBe(true);
  });
  it('ne donne jamais un nombre négatif', () => {
    expect(remplirAnnees('{ans depuis 2030}', 2026)).toBe('0');
  });
});
