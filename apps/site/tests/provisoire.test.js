import { describe, expect, it } from 'vitest';
import { chiffresReels, estProvisoire, marquesReelles, videosAffichables } from '../src/lib/provisoire.js';

describe('textes provisoires jamais affichés', () => {
  it('repère les textes entre crochets', () => {
    expect(estProvisoire('[Marque 1]')).toBe(true);
    expect(estProvisoire('[XX]')).toBe(true);
    expect(estProvisoire('Kobo')).toBe(false);
  });
  it('enlève les marques et chiffres provisoires', () => {
    expect(marquesReelles(['[Marque 1]', 'Kobo'])).toEqual(['Kobo']);
    expect(chiffresReels([{ value: '[XX]', label: 'vidéos' }, { value: '5 jours', label: 'délai' }]))
      .toEqual([{ value: '5 jours', label: 'délai' }]);
  });
  it('en ligne, la galerie ne garde que les vraies vidéos', () => {
    const exemple = { brand: '[Marque]', title: 'Soin' };
    const vraie = { brand: 'Kobo', title: 'Liseuse', hls: 'https://x/playlist.m3u8' };
    expect(videosAffichables([exemple, vraie], true)).toEqual([vraie]);
    expect(videosAffichables([exemple], false)).toEqual([exemple]);
  });
});
