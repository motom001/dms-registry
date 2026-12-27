/* Leiste und Spalten des Universums: dieselben Teile wie in Ablago, aus @basis-app/ui. Hier steht nur, wie sie zusammengesetzt sind;
   Aussehen und Verhalten ändert man dort. Den Inhalt der drei Spalten füllen die übrigen Skripte. */
import { render } from 'preact';
import { APP_BAR_TEXTS_DE, APP_BAR_TEXTS_EN, AppBar, THREE_COLUMNS_TEXTS_DE, THREE_COLUMNS_TEXTS_EN, ThreeColumns } from '@basis-app/ui';

/** Bis zu dieser Fensterbreite stehen die Spalten untereinander (stil.css rechnet mit demselben Wert). */
const SCHMAL = 900;
/** Übliche Breiten: Beim Universum bekommt die Kugel in der Mitte den Platz, bei der Beispielmappe die Mappe rechts. */
const UEBLICH = {
  verbindungen: b => ({ left: b > 1080 ? 218 : 186, middle: b - (b > 1080 ? 218 : 186) - 320 }),
  beispiel: b => ({ left: b > 1080 ? 218 : 186, middle: b > 1080 ? 310 : 250 }),
};

function Oberflaeche({ en, ansicht, ansichten, name, zeichen, suche, offen, spalten, aktion }) {
  return (
    <>
      <AppBar
        brand={
          <>
            {zeichen && <span aria-hidden="true" dangerouslySetInnerHTML={{ __html: zeichen }} />}
            {name}
          </>
        }
        home="#verbindungen"
        appName="Ablago"
        areas={ansichten.map(a => ({ id: a.id, label: a.name, href: `#${a.id}` }))}
        current={ansicht}
        search={suche}
        action={aktion}
        texts={{ ...(en ? APP_BAR_TEXTS_EN : APP_BAR_TEXTS_DE), areas: en ? 'Display' : 'Darstellung', home: name }}
      />
      <ThreeColumns
        place={`universum-${ansicht}`}
        // Die Breiten gelten je Fenstergröße, sonst bliebe die Kugel auf dem großen Bildschirm so klein wie auf dem Laptop.
        person={String(Math.round(innerWidth / 160))}
        storagePrefix="ablago-katalog"
        narrowUpTo={SCHMAL}
        usual={UEBLICH[ansicht]}
        open={offen}
        texts={{ ...(en ? THREE_COLUMNS_TEXTS_EN : THREE_COLUMNS_TEXTS_DE), left: spalten[0], right: spalten[1] }}
        className={ansicht}
      >
        <nav id="pakete" aria-label={spalten[0]} />
        <div id="mitte" />
        <div id="rechts" />
      </ThreeColumns>
    </>
  );
}

window.ABLAGO_OBERFLAECHE = (platz, angaben) =>
  render(
    <Oberflaeche
      {...angaben}
      aktion={
        angaben.auswahl && (
          <button type="button" class="knopf haupt" id="auswahl" onClick={angaben.auswahl.zeige}>
            {angaben.auswahl.text}
          </button>
        )
      }
    />,
    platz,
  );
