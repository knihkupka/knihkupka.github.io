---
permalink: /vanocni-darky/
title: Vánoční dárky z knihkupectví v Novém Strašecí
description: "Tipy na vánoční dárky: knihy pro děti i dospělé, deskové hry, audioknihy a dárkové poukázky. Co nemáme, objednáme. Knihkupectví na náměstí v Novém Strašecí u D6."
breadcrumb: Vánoční dárky
faq:
  - q: Prodáváte dárkové poukázky?
    a: Ano. Dárkovou poukázku koupíte přímo u nás na Komenského náměstí v Novém Strašecí a obdarovaný si za ni vybere knihu, hru nebo audioknihu sám.
  - q: Objednáte knihu, kterou zrovna nemáte?
    a: Většinou ano. Napište nám na WhatsApp nebo e-mail, případně zavolejte na 607 928 760. Když je titul rozebraný, zkoušíme ho sehnat u antikvářů. S vánočními objednávkami se ozvěte co nejdřív.
  - q: Máte otevřeno i před Vánoci a o svátcích?
    a: Běžně máme otevřeno v pondělí až pátek 8:30–17:00 a v sobotu 9:00–11:00. Změny otevírací doby o svátcích hlásíme na Facebooku a na tomto webu.
  - q: Jak se k vám dostanu z dálnice D6?
    a: Sjeďte na exitu 32 Nové Strašecí a pokračujte do centra na Komenského náměstí, je to pár minut. Podrobnosti najdete na stránce [Jak k nám dojet](/jak-k-nam-dojet/).
---
{%- assign shop = site.data.shop -%}

<p class="lead">Knihu pod stromeček s&nbsp;vámi rádi vybereme. Na Komenského náměstí v&nbsp;Novém Strašecí máme knihy pro děti i&nbsp;dospělé, deskové hry, audioknihy a&nbsp;dárkové poukázky. A&nbsp;co zrovna nemáme, zkusíme objednat.</p>

<p class="cta">
  <a class="btn" href="{{ '/' | relative_url }}#navsteva">Otevírací doba a&nbsp;mapa</a>
  <a class="btn btn--line" href="{{ shop.whatsapp }}" rel="noopener">Zeptat se na WhatsApp</a>
  <a class="btn btn--line" href="tel:{{ shop.phone }}">{{ shop.phone_shown }}</a>
</p>

## Tipy na dárky podle toho, pro koho jsou

{% if site.data.facebook.tips %}U&nbsp;tipů najdete příspěvky z&nbsp;našeho [Facebooku]({{ shop.facebook }}) o&nbsp;tom, co k&nbsp;nim máme v&nbsp;regálech.{% endif %}

{% include gift-tips.html %}

## Dárková poukázka, když nevíte

Nevíte, co kdo čte, nebo co už má doma? Dejte mu dárkovou poukázku do Knihkupky. Vybere si sám, knihu, hru i&nbsp;audioknihu, přímo u&nbsp;nás na náměstí.

## Co nemáme, zkusíme objednat

Hledáte konkrétní titul? [Napište nám na WhatsApp]({{ shop.whatsapp }}), [e-mailem](mailto:{{ shop.email }}) nebo zavolejte na {{ shop.phone_shown }}. Většinou knihu objednáme, a&nbsp;když je rozebraná, zkusíme ji sehnat u&nbsp;antikvářů. S&nbsp;objednávkami na Vánoce se ozvěte co nejdřív, ať je to včas pod stromečkem.

## Otevírací doba před Vánoci

{% include special-hours.html caption="Vánoce a svátky" %}
{% include hours.html caption="Běžná otevírací doba" %}

Změny otevírací doby o&nbsp;svátcích hlásíme na [Facebooku]({{ shop.facebook }}).

## Kde nás najdete

Jsme na adrese {{ shop.street }}, {{ shop.postal_code }} {{ shop.city }}. Z&nbsp;dálnice D6 sjedete na exitu 32, z&nbsp;Rakovníka, Kladna i&nbsp;Slaného to autem trvá zhruba dvacet minut a&nbsp;ze Stochova nebo Lán deset. Dárky tu nakoupíte v&nbsp;klidu na náměstí, bez shonu obchodních center. [Jak k&nbsp;nám dojet]({{ '/jak-k-nam-dojet/' | relative_url }}) · [Mapa na Mapy.cz]({{ shop.map_link }})

{% include faq.html %}
