// What the pages are made of: the files of the chapters call these functions.

// The template numbers all the headings, whatever Quarto says. Here the notes have no number,
// and the other headings have it in their titles already.
#set heading(numbering: none)

// The heading that this page's own is under, as a link one level up, and the page's number. A
// chapter is under none.
#let running-head = context {
  let current = here().page()
  let chain = ()
  for it in query(heading) {
    if it.location().page() > current { break }
    chain = chain.filter(above => above.level < it.level)
    chain.push(it)
  }
  if chain.len() > 0 {
    set text(size: 9pt)
    set par(first-line-indent: 0pt, justify: false)
    // A name too long goes on to a second line, and the page's number stays in place.
    grid(
      columns: (1fr, auto),
      column-gutter: 1em,
      if chain.len() > 1 {
        let above = chain.at(-2)
        link(above.location(), above.body)
      } else [],
      str(counter(page).get().first()),
    )
  }
}

// The page's number is in the running head, not at the bottom too.
#set page(header: running-head, footer: none)

// Each section, subsection and note on a page of its own. Chapters are left to the template.
// The labels tell them from the headings of the user's introduction.
#show heading: it => {
  let name = if it.has("label") { str(it.label) } else { "" }
  if it.level > 1 and name.starts-with("note-") {
    pagebreak(weak: true)
    block(below: 1.2em, text(size: 15pt, weight: "bold", fill: accent, hyphenate: false, it.body))
  } else if it.level > 1 and name.starts-with("division-") {
    pagebreak(weak: true)
    // Each level has its own shape, lighter than the one above: a chapter the template's closed
    // box, a section a line above and one below, a subsection a bar at its left, a note none.
    let title(size) = text(size: size, weight: "bold", hyphenate: false, it.body)
    if it.level == 2 {
      block(
        width: 100%,
        below: 1.2cm,
        stroke: (top: 2pt + accent, bottom: 2pt + accent),
        inset: (y: 14pt),
        title(21pt),
      )
    } else {
      block(
        width: 100%,
        below: 1.2cm,
        stroke: (left: 6pt + accent),
        inset: (left: 16pt, y: 8pt),
        title(17pt),
      )
    }
  } else {
    it
  }
}

// What a heading has under it: its notes, or its sections or subsections.
#let listing(title, ..links) = block(below: 1.8em, width: 100%, {
  set par(first-line-indent: 0pt, justify: false)
  strong(title)
  for (name, target) in links.pos() {
    block(above: 0.9em, inset: (left: 1em), link(label(target), name))
  }
})

// The file has room at both sides of the board, for the mark of who is to move.
#let board(file, position) = block(
  above: 1em,
  below: 1.5em,
  width: 100%,
  align(center, image(file, width: 9.9cm, alt: position)),
)

// A move is never broken at the end of a line, nor from its number.
#let main-move(move) = box(strong(move))
#let side-move(move) = box(move)

#let note-text(..parts) = block(width: 100%, {
  set par(first-line-indent: 0pt, justify: false, leading: 0.65em)
  parts.pos().join()
})

#let related(title, ..links) = block(above: 1.8em, width: 100%, {
  set par(first-line-indent: 0pt, justify: false)
  set text(size: 10.5pt)
  strong(title)
  for (name, target) in links.pos() {
    block(above: 0.7em, inset: (left: 1em), link(label(target), name))
  }
})
