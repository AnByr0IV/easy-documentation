
// ============================================================================
// Document styling
// ============================================================================

#let horizontalrule = line(
  start: (0%, 0%),
  end: (100%, 0%)
)

#show terms: it => {
  it.children
    .map(child => [
      #strong[#child.term]
      #block(inset: (left: 1.5em, top: -0.4em))[
        #child.description
      ]
    ])
    .join()
}

#set table(
  inset: 6pt,
  stroke: none
)

// Default width for embedded images
#set image(width: 50%)

#show figure.where(
  kind: table
): set figure.caption(
  position: $if(table-caption-position)$$table-caption-position$$else$top$endif$
)

#show figure.where(
  kind: image
): set figure.caption(
  position: $if(figure-caption-position)$$figure-caption-position$$else$bottom$endif$
)



// ============================================================================
// Document configuration
// ============================================================================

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

  set text(
    lang: lang,
    region: region,
    font: font,
    size: fontsize,
  )

  set heading(numbering: sectionnumbering)

  // --------------------------------------------------------------------------
  // Title page
  // --------------------------------------------------------------------------

  place(top, float: true, scope: "parent", clearance: 20mm)[

    // University / team logo
    #align(center)[
      #image("docs/assets/MNR_logo.jpg", width: 60%)
    ]

    // Title and subtitle
    #if title != none {
      align(center)[
        #block(inset: 2em)[
          #text(weight: "bold", size: 1.5em)[#title]

          #(if subtitle != none {
            parbreak()
            text(weight: "bold", size: 1.25em)[#subtitle]
          })
        ]
      ]
    }

    // Authors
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

    // Date
    #if date != none {
      align(center)[
        #block(inset: 1em)[#date]
      ]
    }

    // Abstract
    #if abstract != none {
      block(inset: 2em)[
        #text(weight: "semibold")[Abstract] #h(1em) #abstract
      ]
    }
  ]

  doc
}

// ============================================================================
// Text processing
// ============================================================================

$if(smart)$
$else$
#set smartquote(enabled: false)
$endif$

$for(header-includes)$
$header-includes$
$endfor$


// ============================================================================
// Document layout and metadata
// ============================================================================

#show: doc => conf(
$if(title)$
  title: [$title$],
$endif$
$if(subtitle)$
  subtitle: [$subtitle$],
$endif$
$if(author)$
  authors: (
$for(author)$
$if(author.name)$
    (
      name: [$author.name$],
      affiliation: [$author.affiliation$],
      email: [$author.email$]
    ),
$else$
    (
      name: [$author$],
      affiliation: "",
      email: ""
    ),
$endif$
$endfor$
  ),
$endif$
$if(keywords)$
  keywords: ($for(keywords)$$keyword$$sep$,$endfor$),
$endif$
$if(date)$
  date: [$date$],
$endif$
$if(lang)$
  lang: "$lang$",
$endif$
$if(region)$
  region: "$region$",
$endif$
$if(abstract)$
  abstract: [$abstract$],
$endif$
$if(margin)$
  margin: ($for(margin/pairs)$$margin.key$: $margin.value$,$endfor$),
$endif$
$if(papersize)$
  paper: "$papersize$",
$endif$
$if(mainfont)$
  font: ("$mainfont$",),
$endif$
$if(fontsize)$
  fontsize: $fontsize$,
$endif$
$if(section-numbering)$
  sectionnumbering: "$section-numbering$",
$endif$
  pagenumbering: $if(page-numbering)$"$page-numbering$"$else$none$endif$,
  cols: $if(columns)$$columns$$else$1$endif$,
  doc,
)


// ============================================================================
// Logo and page header
// ============================================================================

// Running header: logo on pages after the title page.
// The page configuration is applied after Pandoc's conf() call.
#set page(
  header: context {
    if counter(page).get().first() > 1 {
      align(right)[
        #image("docs/assets/MNR_logo.jpg", width: 30mm)
      ]
    }
  }
)


// ============================================================================
// Content before the main document
// ============================================================================

$for(include-before)$
$include-before$
$endfor$


// ============================================================================
// Table of contents
// ============================================================================

$if(toc)$
#pagebreak()

#outline(
  title: auto,
  depth: $toc-depth$
)

#pagebreak()
$endif$


// ============================================================================
// Main document
// ============================================================================

$body$


// ============================================================================
// Bibliography and additional content
// ============================================================================

$if(citations)$
$if(csl)$
#set bibliography(style: "$csl$")
$elseif(bibliographystyle)$
#set bibliography(style: "$bibliographystyle$")
$endif$
$if(bibliography)$
#bibliography($for(bibliography)$"$bibliography$"$sep$,$endfor$)
$endif$
$endif$

$for(include-after)$
$include-after$
$endfor$
