import { describe, it, expect } from 'vitest';
import pricing from '../src/data/pricing.json';
import { computeQuote, formatEuro } from '../src/lib/quote.js';

describe('computeQuote', () => {
  it('vidéo organique seule : 200 €', () => {
    expect(computeQuote(pricing, { format: 'organique', quantity: 1 }).total).toBe(200);
  });

  it('vidéo publicité seule : 300 €', () => {
    expect(computeQuote(pricing, { format: 'publicite', quantity: 1 }).total).toBe(300);
  });

  it('pack de 3 vidéos organiques : -10 %, soit 540 €', () => {
    expect(computeQuote(pricing, { format: 'organique', quantity: 3 }).total).toBe(540);
  });

  it('pack de 3 vidéos publicité : 810 €', () => {
    expect(computeQuote(pricing, { format: 'publicite', quantity: 3 }).total).toBe(810);
  });

  it('les options coûtent plus cher en formule publicité', () => {
    const org = computeQuote(pricing, { format: 'organique', quantity: 1, options: ['express', 'sources'] });
    const ads = computeQuote(pricing, { format: 'publicite', quantity: 1, options: ['express', 'sources'] });
    expect(org.total).toBe(200 + 50 + 50);
    expect(ads.total).toBe(300 + 90 + 60);
  });

  it('les enfants ne changent pas le total mais ajoutent une mention sur devis', () => {
    const quote = computeQuote(pricing, { format: 'organique', quantity: 1, onQuote: ['enfants'] });
    expect(quote.total).toBe(200);
    expect(quote.onQuote).toHaveLength(1);
  });

  it('une quantité autre que 1 ou le pack retombe sur 1 vidéo', () => {
    expect(computeQuote(pricing, { format: 'organique', quantity: 7 }).total).toBe(200);
  });

  it('refuse un format inconnu', () => {
    expect(() => computeQuote(pricing, { format: 'inconnu', quantity: 1 })).toThrow();
  });
});

describe('formatEuro', () => {
  it('écrit les montants à la française', () => {
    expect(formatEuro(1234)).toMatch(/1\s234 €/);
  });
});

// Mêmes cas de référence que le service Python (data/contrats/devis-cas.json).
import casDeReference from '../../../data/contrats/devis-cas.json';
describe('cas de référence partagés avec le service', () => {
  for (const cas of casDeReference.cases) {
    it(cas.name, () => {
      const quote = computeQuote(pricing, cas.selection);
      expect(quote.total).toBe(cas.total);
      expect(quote.onQuote.length).toBe(cas.onQuoteCount ?? 0);
    });
  }
});
