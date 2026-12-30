// Quarto's own partial for its book template (orange-book 0.7.1, MIT-0), of Quarto 1.11,
// changed: the page, the size of the text, the palette, the title page. To be compared with
// Quarto's when that changes.
#import "@preview/orange-book:0.7.1": book, part, chapter, appendices
#import "palette.typ": paper, ink, accent, cover-file

// Without a date, the same book is the same file.
#set document(date: none)
#set page(fill: paper)
#set text(fill: ink)

#show: book.with(
  title: if cover-file == none {
    text(size: 1.3em, fill: accent, tracking: 0.04em)[$title$]
  } else [],
$if(subtitle)$
  subtitle: if cover-file == none {
    text(style: "italic", size: 0.8em)[$subtitle$]
  } else [],
$endif$
$if(by-author)$
  author: if cover-file == none {
    "$for(by-author)$$it.name.literal$$sep$, $endfor$"
  } else { "" },
$endif$
$if(lang)$
  lang: "$lang$",
$endif$
  main-color: accent,
  logo: none,
  // The user's cover, whole: what it leaves of the page has the color of the paper.
  cover: if cover-file == none { none } else {
    block(width: 100%, height: 100%, fill: paper,
      image(cover-file, width: 100%, height: 100%, fit: "contain"))
  },
  cover-background: none,
  // Chapter titles in a closed box.
  heading-style: 1,
  font-size: 12pt,
  width: 17cm,
  height: 24cm,
  margin: (x: 2cm, bottom: 2cm, top: 2.5cm),
$if(toc-depth)$
  outline-depth: $toc-depth$,
$endif$
)
