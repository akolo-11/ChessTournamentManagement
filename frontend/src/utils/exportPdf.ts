
import jsPDF from 'jspdf';
import autoTable from 'jspdf-autotable';
import type { Tournament } from '../types';
import { getStandings } from '../data/helpers';

let fontBase64Promise: Promise<string> | undefined;

async function loadFontBase64(): Promise<string> {
  if (!fontBase64Promise) {
    fontBase64Promise = fetch('/fonts/NotoSans-Regular.ttf')
      .then(response => {
        if (!response.ok) {
          throw new Error('Не удалось загрузить шрифт Noto Sans');
        }
        return response.arrayBuffer();
      })
      .then(buffer => {
        const bytes = new Uint8Array(buffer);
        const chunkSize = 0x8000;
        let binary = '';

        for (let i = 0; i < bytes.length; i += chunkSize) {
          binary += String.fromCharCode(
            ...bytes.subarray(i, i + chunkSize),
          );
        }

        return btoa(binary);
      });

    fontBase64Promise.catch(() => {
      fontBase64Promise = undefined;
    });
  }

  return fontBase64Promise;
}

export async function exportTournamentToPdf(
  tournament: Tournament,
): Promise<void> {
  const fontBase64 = await loadFontBase64();
  const doc = new jsPDF();

  doc.addFileToVFS('NotoSans-Regular.ttf', fontBase64);
  doc.addFont('NotoSans-Regular.ttf', 'NotoSans', 'normal');
  doc.setFont('NotoSans', 'normal');

  doc.setFontSize(14);
  doc.text(tournament.name, 14, 18);

  doc.setFontSize(10);
  doc.text(`${tournament.location} · ${tournament.startDate}`, 14, 24);

  const standings = getStandings(tournament);

  autoTable(doc, {
    startY: 30,
    head: [['#', 'Игрок', 'Рейтинг', 'Федерация', 'Партий', 'Очки']],
    body: standings.map((s, i) => [
      i + 1,
      s.player.name,
      s.player.rating,
      s.player.federation,
      s.played,
      s.score,
    ]),
    styles: {
      font: 'NotoSans',
      fontStyle: 'normal',
    },
    headStyles: {
      font: 'NotoSans',
      fontStyle: 'normal',
    },
  });

  const filename =
    `${tournament.name || 'tournament'}.pdf`
      .replace(/[<>:"/\\|?*\u0000-\u001F]/g, '_')
      .trim();

  doc.save(filename);
}
