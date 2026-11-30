%% gazi-numarali.bst
%% Gazi Üniversitesi FBE Tez Yazım Kılavuzu, 3.12.1 "Metin içinde numara ile kaynak gösterme".
%%  - Kaynaklar metindeki ILK ATIF SIRASIYLA numaralanir (siralama yok; unsrt gibi).
%%  - Bicim: Soyad, A., Soyad, B. ve Soyad, C. (Yil). Baslik. \textit{Dergi}, cilt(sayi), sayfa. DOI
%%  - Cikti, sablonun KAYNAKLAR listesiyle ayni enumerate ortamidir (tez_ayarlar.tex enumitem yukler).
%% Yazar adlari .bib'de "{Soyad}, A. B." olarak (bas harfler hazir) verilir: BibTeX'in {f.} kisaltmasi
%% UTF-8 cok baytli harfleri (S, O, I ...) bozdugu icin bas harfler scripts/literature/gen_final.py'de
%% uretilir ve burada {ff} ile aynen yazilir.

ENTRY
  { author title journal booktitle year volume number pages doi eprint howpublished publisher url }
  {}
  { }

INTEGERS { nameptr namesleft numnames nitems }

STRINGS { s t u }

FUNCTION {not}
{   { #0 }
    { #1 }
  if$
}

FUNCTION {format.names}
{ 's :=
  #1 'nameptr :=
  s num.names$ 'numnames :=
  numnames 'namesleft :=
  "" 't :=
    { namesleft #0 > }
    { s nameptr "{vv~}{ll}{, ff}{, jj}" format.name$ 'u :=
      nameptr #1 >
        { namesleft #1 >
            { t ", " * u * 't := }
            { u "others" =
                { t " vd." * 't := }
                { t " ve " * u * 't := }
              if$
            }
          if$
        }
        { u 't := }
      if$
      nameptr #1 + 'nameptr :=
      namesleft #1 - 'namesleft :=
    }
  while$
  t
}

FUNCTION {format.head}
{ author empty$
    { "" }
    { author format.names " " * }
  if$
  year empty$
    { "(t.y.). " * }
    { "(" * year * "). " * }
  if$
}

FUNCTION {format.title}
{ title empty$
    { "" }
    { title add.period$ " " * }
  if$
}

FUNCTION {format.vol.pages}
{ volume empty$
    { "" }
    { number empty$
        { ", " volume * }
        { ", " volume * "(" * number * ")" * }
      if$
    }
  if$
  pages empty$
    'skip$
    { ", " * pages * }
  if$
}

FUNCTION {format.link}
{ doi empty$
    { eprint empty$
        { url empty$
            { "" }
            { " \url{" url * "}" * }
          if$
        }
        { " arXiv:" eprint * }
      if$
    }
    { " \url{https://doi.org/" doi * "}" * }
  if$
}

FUNCTION {output.bibitem}
{ newline$
  "\bibitem{" cite$ * "}" * write$
  newline$
  nitems #1 + 'nitems :=
}

FUNCTION {finish}
{ write$
  newline$
}

FUNCTION {article}
{ output.bibitem
  format.head format.title *
  "\textit{" * journal * "}" * format.vol.pages * "." *
  format.link *
  finish
}

FUNCTION {inproceedings}
{ output.bibitem
  format.head format.title *
  "\textit{" * booktitle * "}" * format.vol.pages * "." *
  format.link *
  finish
}

FUNCTION {book}
{ output.bibitem
  format.head
  "\textit{" * title * "}" *
  publisher empty$
    { "." * }
    { ". " * publisher * "." * }
  if$
  format.link *
  finish
}

FUNCTION {misc}
{ output.bibitem
  format.head format.title *
  howpublished empty$
    'skip$
    { "\textit{" * howpublished * "}." * }
  if$
  format.link *
  finish
}

FUNCTION {incollection} { inproceedings }
FUNCTION {conference} { inproceedings }
FUNCTION {phdthesis} { misc }
FUNCTION {mastersthesis} { misc }
FUNCTION {techreport} { misc }
FUNCTION {default.type} { misc }

READ

FUNCTION {begin.bib}
{ #0 'nitems :=
  "\begin{enumerate}[label=\arabic*., itemsep=\baselineskip]" write$
  newline$
}

FUNCTION {end.bib}
{ nitems #0 =
    { "\item[] Henüz atıf yok." write$ newline$ }
    'skip$
  if$
  "\end{enumerate}" write$
  newline$
}

EXECUTE {begin.bib}

ITERATE {call.type$}

EXECUTE {end.bib}
