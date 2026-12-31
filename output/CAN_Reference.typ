// Custom formatting and document styling
#let horizontalrule = line(start: (25%,0%), end: (75%,0%))

#show terms: it => {
  it.children
    .map(child => [
      #strong[#child.term]
      #block(inset: (left: 1.5em, top: -0.4em))[#child.description]
      ])
    .join()
}

#set table(
  inset: 6pt,
  stroke: none
)

#show figure.where(
  kind: table
): set figure.caption(position: top)

#show figure.where(
  kind: image
): set figure.caption(position: bottom)

// Load the document configuration
#let content-to-string(content) = {
  if content.has("text") {
    content.text
  } else if content.has("children") {
    content.children.map(content-to-string).join("")
  } else if content.has("body") {
    content-to-string(content.body)
  } else if content == [ ] {
    " "
  }
}
#let conf(
  title: none,
  subtitle: none,
  authors: (),
  keywords: (),
  date: none,
  abstract: none,
  cols: 1,
  margin: (x: 1.25in, y: 1.25in),
  paper: "us-letter",
  lang: "en",
  region: "US",
  font: (),
  fontsize: 11pt,
  sectionnumbering: none,
  pagenumbering: "1",
  doc,
) = {
  set document(
    title: title,
    author: authors.map(author => content-to-string(author.name)),
    keywords: keywords,
  )
  set page(
    paper: paper,
    margin: margin,
    numbering: pagenumbering,
    columns: cols,
    )
  set par(justify: true)
  set text(lang: lang,
           region: region,
           font: font,
           size: fontsize)
  set heading(numbering: sectionnumbering)

  place(top, float: true, scope: "parent", clearance: 4mm)[
  #if title != none {
    align(center)[#block(inset: 2em)[
      #text(weight: "bold", size: 1.5em)[#title]
      #(if subtitle != none {
        parbreak()
        text(weight: "bold", size: 1.25em)[#subtitle]
      })
    ]]
  }

  #if authors != none and authors != [] {
    let count = authors.len()
    let ncols = calc.min(count, 3)
    grid(
      columns: (1fr,) * ncols,
      row-gutter: 1.5em,
      ..authors.map(author =>
          align(center)[
            #author.name \
            #author.affiliation \
            #author.email
          ]
      )
    )
  }

  #if date != none {
    align(center)[#block(inset: 1em)[
      #date
    ]]
  }

  #if abstract != none {
    block(inset: 2em)[
    #text(weight: "semibold")[Abstract] #h(1em) #abstract
    ]
  }
  ]

  doc
}
// Configure text processing and additional header content


#set page(
  header: context {
    if counter(page).get().first() > 1 {
      align(right)[
        image("docs/assets/MNR_logo.jpg", width: 18mm)
      ]
    }
  }
)

// Configure the document layout and metadata
#show: doc => conf(
  title: [CAN Reference Manual],
  subtitle: [Monash Nova Rover],
  authors: (
    ( name: [Monash Nova Rover],
      affiliation: "",
      email: "" ),
    ),
  date: [2026-12-31],
  paper: "a4",
  font: ("Latin Modern Roman",),
  fontsize: 10pt,
  pagenumbering: "1",
  cols: 1,
  doc,
)


// Title page logo
// Insert the logo as a floating title-page element.
// Note: This appears in the document body after conf(), so the underlying
// conf() title-page layout may need further adjustment for ideal positioning.

// Insert content before the main document

// Table of contents
#pagebreak()

#outline(
  title: auto,
  depth: 3
)

#pagebreak()

// Main document body
= CAN Reference
<can-reference>
= Project A
<project-a>
== Overview
<overview>
This is the CAN documentation for Project A.

== CAN Interface
<can-interface>
#figure(
  align(center)[#table(
    columns: 2,
    align: (auto,auto,),
    table.header([Parameter], [Value],),
    table.hline(),
    [Node ID], [1],
    [Bitrate], [500 kbit/s],
  )]
  , kind: table
  )

== Transmitted Messages
<transmitted-messages>
#figure(
  align(center)[#table(
    columns: 3,
    align: (auto,auto,auto,),
    table.header([Message], [COB-ID], [Description],),
    table.hline(),
    [Heartbeat], [0x701], [Node heartbeat],
  )]
  , kind: table
  )

#horizontalrule

= Project B
<project-b>
== Overview
<overview-1>
This is the CAN documentation for Project B.

== CAN Interface
<can-interface-1>
#figure(
  align(center)[#table(
    columns: 2,
    align: (auto,auto,),
    table.header([Parameter], [Value],),
    table.hline(),
    [Node ID], [2],
    [Bitrate], [500 kbit/s],
  )]
  , kind: table
  )

== Transmitted Messages
<transmitted-messages-1>
#figure(
  align(center)[#table(
    columns: 3,
    align: (auto,auto,auto,),
    table.header([Message], [COB-ID], [Description],),
    table.hline(),
    [Heartbeat], [0x702], [Node heartbeat],
  )]
  , kind: table
  )

#horizontalrule

// Append bibliography and additional content
