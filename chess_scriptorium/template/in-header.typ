// The template keeps a column 1.2cm wide for the chapters' numbers, which are not there: the
// entries are widened by it. Each one, not the whole contents: their title breaks the page,
// which Typst forbids inside a container.
#show outline: it => {
  show outline.entry: entry => pad(left: -1.2cm, entry)
  it
}
