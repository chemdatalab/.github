# `chemdatalab/.github`

Centrální konfigurace výukových repozitářů organizace **Chemical Data Lab @ KFC PřF UPOL**.

## Obsah

- `themes/upol-16x9.css` — jednotné Marp CSS téma 16:9 vycházející z oficiální šablony UPOL (`#006BAB`, `#44546A`, `#ED7D31`).
- `.github/workflows/build-course.yml` — znovupoužitelný GitHub Actions workflow, který z `slides/*.md` sestaví HTML, PDF a PPTX, vygeneruje web kurzu a nasadí ho na GitHub Pages (při pushi Git tagu vytvoří i GitHub Release).
- `scripts/generate_site.py` — generátor rozcestníku kurzu (`index.html`) a HTML verzí cvičení v Markdownu.
