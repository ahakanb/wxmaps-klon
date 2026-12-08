* scripts/wxmaps_cola_euro.gs
* 5 Kita (euro, na, sa, af, aus) x 8 Sinoptik Kart — Orijinal COLA/wxmaps Stili

function main(args)
  ncfile  = subwrd(args, 1)
  rundate = subwrd(args, 2)
  runhr   = subwrd(args, 3)
  fhr     = subwrd(args, 4)
  fhr_tag = subwrd(args, 5)
  wday    = subwrd(args, 6)
  outdir  = subwrd(args, 7)
  mpdset  = subwrd(args, 8)
  has_cld = subwrd(args, 9)
  if (outdir = ''); outdir = 'site/maps'; endif
  if (mpdset = ''); mpdset = 'hires'; endif
  if (has_cld = ''); has_cld = 0; endif

  'reinit'
  'sdfopen 'ncfile

  'set display color white'
  'set grads off'
  'set t 1'
  'q time'
  vstr = subwrd(result, 3)
  vhr  = substr(vstr, 1, 2)
  vday = substr(vstr, 4, 2)
  vmon = substr(vstr, 6, 3)
  vyr  = substr(vstr, 9, 4)

  mons = 'JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'
  rmon_idx = substr(rundate, 5, 2) + 0
  rmon = subwrd(mons, rmon_idx)
  rday = substr(rundate, 7, 2)
  ryr  = substr(rundate, 1, 4)

  if (fhr = 0)
    left_txt = 'GFS Analysis: 'vhr'Z 'wday' 'vday' 'vmon' 'vyr
  else
    left_txt = fhr_tag' GFS Issued: 'runhr'Z'rday''rmon''ryr' Valid: 'vhr'Z 'wday' 'vday' 'vmon' 'vyr
  endif

* Ortak sabit renkler (90..99)
  'set rgb 90 115  32  32'
  'set rgb 91 150 150 150'
  'set rgb 92 115 115 115'
  'set rgb 93 230 250 255'
  'set rgb 94 238 238 238'
  'set rgb 95 224 224 224'
  'set rgb 96 208 208 208'
  'set rgb 97 190 190 190'
  'set rgb 98 254 247 238'
  'set rgb 99 172 172 172'

* Turetilmis kuresel alanlari tek seferde hesapla
  'set lon 0 359.75'
  'set lat -90 90'
  'define thk = (hgtprs(lev=500)-hgtprs(lev=1000))/10'
  'define topo = maskout(hgtsfc, landsfc-0.5)'
  'set lev 500'
  'define vort500 = smth9(hcurl(ugrdprs,vgrdprs))*1e5'
  'set lev 700'
  'define vvel700 = vvelprs*36'
  'set lev 200'
  'define wspd200 = mag(ugrdprs,vgrdprs)'
  'set lev 850'
  'define tmp850 = tmpprs - 273.15'

  regs = 'euro na sa af aus'
  r = 1
  while (r <= 5)
    reg = subwrd(regs, r)

*   =========================================================================
*   1) 500mb Heights (dam), Vorticity (1e-5/sec) — Seffaf Notr Zemin
*   =========================================================================
    rc = setupmap(mpdset, reg)
    rc = drawbase(1)
    'set lev 500'

    'set rgb 21  68  66 168 235' ; 'set rgb 22  95  95 192 225' ; 'set rgb 23 125 125 214 215'
    'set rgb 24 158 160 230 200' ; 'set rgb 25 192 195 244 180' ; 'set rgb 26 220 225 248 150'
    'set rgb 27 244 246 248'
    'set rgb 28 242 206 202 150' ; 'set rgb 29 226 168 160 180' ; 'set rgb 30 205 130 122 200'
    'set rgb 31 182  92  84 215' ; 'set rgb 32 156  62  54 225' ; 'set rgb 33 130  38  34 235'

    'set gxout shaded'
    'set clevs -12 -10 -8 -6 -4 -2 2 4 6 8 10 12'
    'set ccols 21 22 23 24 25 26 -1 28 29 30 31 32 33'
    'd vort500'

    rc = drawbdr(reg)

    'set gxout contour'
    'set cstyle 1'
    if (reg = 'na')
      'set cint 6'
    else
      'set cint 3'
    endif
    'set ccolor 1'
    'set cthick 4'
    'set clab masked'
    'set clopts 1 5 0.085'
    'd hgtprs/10'

    cols1 = '33 32 31 30 29 28 27 26 25 24 23 22 21'
    lbls1 = '12 10 8 6 4 2 -2 -4 -6 -8 -10 -12'
    rc = drawqbar(cols1, lbls1, 13, 12, 0)
    rc = drawfrm(left_txt, '500mb Heights (dam), Vorticity (1e-5/sec)')
    'gxprint 'outdir'/'reg'1.'fhr_tag'.png x960 y742 white'

*   =========================================================================
*   2) SLP (mb-1000), 1000-500mb Thickness (dam) + Renk Barinda Siyah 540
*   =========================================================================
    rc = setupmap(mpdset, reg)
    rc = drawbase(1)

    'set rgb 21  30  80 170 220' ; 'set rgb 22  55 110 190 220' ; 'set rgb 23  85 140 210 220'
    'set rgb 24 115 170 225 220' ; 'set rgb 25 145 195 236 220' ; 'set rgb 26 172 215 244 220'
    'set rgb 27 195 228 248 220' ; 'set rgb 28 212 236 250 220' ; 'set rgb 29 224 241 251 220'
    'set rgb 30 232 245 252 220' ; 'set rgb 31 240 248 253 220'
    'set rgb 32 248 243 222 220' ; 'set rgb 33 248 232 184 220' ; 'set rgb 34 246 216 142 220'
    'set rgb 35 242 196 108 220' ; 'set rgb 36 238 174  82 220' ; 'set rgb 37 232 150  64 220'
    'set rgb 38 224 124  50 220' ; 'set rgb 39 214  98  44 220' ; 'set rgb 40 200  74  42 220'
    'set rgb 41 182  54  40 220' ; 'set rgb 42 162  42  38 220' ; 'set rgb 43 140  32  34 220'
    'set rgb 44 118  24  30 220'

    'set gxout shaded'
    'set clevs 480 486 492 498 504 510 516 522 528 534 540 546 552 558 564 570 576 582 588 594 600 606 612'
    'set ccols 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44'
    'd thk'

    'set rgb 45  95 162 215' ; 'set rgb 46 218 138  68'
    'set gxout contour'
    'set cstyle 1'
    'set cthick 2'
    'set clab masked'
    'set clopts 45 3 0.07'
    'set clevs 480 486 492 498 504 510 516 522 528 534'
    'set ccolor 45'
    'd thk'

    'set clopts 46 3 0.07'
    'set clevs 546 552 558 564 570 576 582 588 594 600'
    'set ccolor 46'
    'd thk'

    'set clevs 540'
    'set ccolor 1'
    'set cthick 7'
    'set clopts 1 5 0.085'
    'd thk'

    rc = drawbdr(reg)

    'set rgb 51 115   0 185' ; 'set rgb 52  70  50 225' ; 'set rgb 53   0 120 235'
    'set rgb 54   0 170 205' ; 'set rgb 55   0 185 110' ; 'set rgb 56  30 195  30'
    'set rgb 57 125 205  20' ; 'set rgb 58 205 195  20' ; 'set rgb 59 235 150  20'
    'set rgb 60 235 100  20' ; 'set rgb 61 225  45  35' ; 'set rgb 62 205  20  95'
    'set rgb 63 175  15 150'

    'set gxout contour'
    'set cstyle 1'
    'set cthick 6'
    'set clab masked'
    'set clopts -1 6 0.095'
    'set clevs 52 56 60 64 68 72 76 80 84 88 92 96'
    'set ccols 51 51 51 51 51 51 51 52 52 53 53 54'
    'd prmslmsl/100 - 900'

    'set cstyle 1'
    'set clab %02.0f'
    'set clevs 0 4 8 12 16 20 24 28 32 36 40 44 48'
    'set ccols 55 56 56 57 58 59 60 61 62 63 63 63 63'
    'd prmslmsl/100 - 1000'
    'set clab auto'

    cols2 = '44 43 42 41 40 39 38 37 36 35 34 33 32 31 30 29 28 27 26 25 24 23 22 21'
    lbls2 = '612 . 600 . 588 . 576 . 564 . 552 . 540 . 528 . 516 . 504 . 492 . 480'
    rc = drawqbar(cols2, lbls2, 24, 23, 13)
    rc = drawfrm(left_txt, 'SLP (mb-1000), 1000-500mb Thickness (dam)')
    'gxprint 'outdir'/'reg'2.'fhr_tag'.png x960 y742 white'

*   =========================================================================
*   3) 24hr Precipitation (mm)
*   =========================================================================
    if (fhr >= 24)
      rc = setupmap(mpdset, reg)
      rc = drawbase(1)

      'set rgb 21 212 212 212' ; 'set rgb 22 175 175 175' ; 'set rgb 23 165 218 255'
      'set rgb 24  95 175 255' ; 'set rgb 25  35 125 245' ; 'set rgb 26   0  75 215'
      'set rgb 27  70 210  80' ; 'set rgb 28   0 175  30' ; 'set rgb 29 145 235  45'
      'set rgb 30 250 235  40' ; 'set rgb 31 245 125  20' ; 'set rgb 32 160  20  20'

      'set gxout shaded'
      'set clevs 0.2 1 4 8 12 18 24 30 40 50 70 90'
      'set ccols -1 21 22 23 24 25 26 27 28 29 30 31 32'
      'd apcp24'

      rc = drawbdr(reg)

      cols3 = '32 31 30 29 28 27 26 25 24 23 22 21'
      lbls3 = '90 70 50 40 30 24 18 12 8 4 1 0.2'
      rc = drawqbar(cols3, lbls3, 12, 12, 0)
      rc = drawfrm(left_txt, '24hr Precipitation (mm)')
      'gxprint 'outdir'/'reg'3.'fhr_tag'.png x960 y742 white'
    endif

*   =========================================================================
*   4) 850mb Temperature (C), RH (%), Streamlines
*   =========================================================================
    rc = setupmap(mpdset, reg)
    rc = drawbase(1)
    'set lev 850'

    'set rgb 21 210 234 210  50' ; 'set rgb 22 194 224 194  68'
    'set rgb 23 178 214 178  86' ; 'set rgb 24 162 204 162 104'
    'set rgb 25 146 194 146 122' ; 'set rgb 26 130 184 130 138'
    'set rgb 27 115 172 115 155'

    'set gxout shaded'
    'set clevs 65 70 75 80 85 90 95'
    'set ccols -1 21 22 23 24 25 26 27'
    'd rhprs'

    'set gxout stream'
    'set strmden 5'
    'set ccolor 92'
    'set cthick 2'
    'd ugrdprs;vgrdprs'

    rc = drawbdr(reg)

    'set rgb 31 110   0 180' ; 'set rgb 32  70  30 220' ; 'set rgb 33  20  90 240'
    'set rgb 34   0 145 235' ; 'set rgb 35   0 180 200' ; 'set rgb 36   0 190 140'
    'set rgb 37  20 195  50' ; 'set rgb 39 145 200  20' ; 'set rgb 40 210 195  20'
    'set rgb 41 235 165  20' ; 'set rgb 42 238 120  25' ; 'set rgb 43 230  70  35'
    'set rgb 44 220  30  65' ; 'set rgb 45 195  20 135'

    'set gxout contour'
    'set cstyle 1'
    'set cthick 5'
    'set clab masked'
    'set clopts -1 5 0.085'
    'set clevs -34 -32 -30 -28 -26 -24 -22 -20 -18 -16 -14 -12 -10 -8 -6 -4 -2 2 4 6 8 10 12 14 16 18 20 22 24 26 28 30 32 34'
    'set ccols  31  31  31  31  32  32  32  32  33  33  33  34  34 35 35 36 37 39 39 40 40 41 41 42 42 43 43 44 44 45 45 45 45 45'
    'd tmp850'

    'set cstyle 1'
    'set clevs 0'
    'set ccolor 1'
    'set cthick 7'
    'set clopts 1 6 0.095'
    'd tmp850'

    cols4 = '27 26 25 24 23 22 21'
    lbls4 = '95 90 85 80 75 70 65'
    rc = drawqbar(cols4, lbls4, 7, 7, 0)
    rc = drawfrm(left_txt, '850mb Temperature (C), RH (%), Streamlines')
    'gxprint 'outdir'/'reg'4.'fhr_tag'.png x960 y742 white'

*   =========================================================================
*   5) 200mb Streamlines and Isotachs (m/s)
*   =========================================================================
    rc = setupmap(mpdset, reg)
    rc = drawbase(1)
    'set lev 200'

    'set rgb 21 236 222 250 155' ; 'set rgb 22 214 192 242 175'
    'set rgb 23 188 158 232 195' ; 'set rgb 24 158 122 218 210'
    'set rgb 25 126  88 200 225' ; 'set rgb 26  92  56 172 235'
    'set rgb 27  60  28 135 245'

    'set gxout shaded'
    'set clevs 30 40 50 60 70 80 90'
    'set ccols -1 21 22 23 24 25 26 27'
    'd wspd200'

    'set gxout stream'
    'set strmden 6'
    'set ccolor 92'
    'set cthick 3'
    'd ugrdprs;vgrdprs'

    rc = drawbdr(reg)

    cols5 = '27 26 25 24 23 22 21'
    lbls5 = '90 80 70 60 50 40 30'
    rc = drawqbar(cols5, lbls5, 7, 7, 0)
    rc = drawfrm(left_txt, '200mb Streamlines and Isotachs (m/s)')
    'gxprint 'outdir'/'reg'5.'fhr_tag'.png x960 y742 white'

*   =========================================================================
*   6) Precipitable Water (mm) and CAPE (J/kg) — Cok Renkli CAPE Konturlari
*   =========================================================================
    rc = setupmap(mpdset, reg)

    'set rgb 21 118 115 110' ; 'set rgb 22 142 138 130' ; 'set rgb 23 166 160 146'
    'set rgb 24 188 178 158' ; 'set rgb 25 210 198 172' ; 'set rgb 26 220 212 192'
    'set rgb 27 196 202 236' ; 'set rgb 28 166 176 238' ; 'set rgb 29 136 146 234'
    'set rgb 30 108 116 218' ; 'set rgb 31  84  88 190' ; 'set rgb 32  64  64 158'
    'set rgb 33  58 118 118' ; 'set rgb 34  46 142  92' ; 'set rgb 35  58 166  68'
    'set rgb 36  96 188  52' ; 'set rgb 37 146 208  42' ; 'set rgb 38 198 224  36'
    'set rgb 39 238 238  32' ; 'set rgb 40 252 252  80'

    'set gxout shaded'
    'set clevs 6 9 12 15 18 21 24 27 30 33 36 39 42 45 48 51 54 57 60'
    'set ccols 21 22 23 24 25 26 27 28 29 30 31 32 33 34 35 36 37 38 39 40'
    'd pwatclm'

    rc = drawbdr(reg)

    'set rgb 47 252 222 208' ; 'set rgb 48 245 162 125' ; 'set rgb 49 238 108  55'
    'set rgb 50 220  52  32' ; 'set rgb 51 175  22  22'

    'set gxout contour'
    'set cstyle 1'
    'set clevs 200 500 1000 1500 2000 2500 3000 3500 4000'
    'set ccols 47 48 49 50 51 51 51 51 51'
    'set cthick 5'
    'set clab masked'
    'set clopts -1 5 0.082'
    'd capesfc'

    cols6 = '40 39 38 37 36 35 34 33 32 31 30 29 28 27 26 25 24 23 22 21'
    lbls6 = '60 . 54 . 48 . 42 . 36 . 30 . 24 . 18 . 12 . 6'
    rc = drawqbar(cols6, lbls6, 20, 19, 0)
    rc = drawfrm(left_txt, 'Precipitable Water (mm) and CAPE (J/kg)')
    'gxprint 'outdir'/'reg'6.'fhr_tag'.png x960 y742 white'

*   =========================================================================
*   7) Analiz (00hr): RH > 70% (800/500/300mb) | Tahmin (24-336hr): Cloud Cover > 50%
*   =========================================================================
    rc = setupmap(mpdset, reg)
    rc = drawbase(1)

    'set rgb 21 155 162 245  55' ; 'set rgb 22 125 132 235  82' ; 'set rgb 23  95 102 220 110'
    'set rgb 24 148 225 148  55' ; 'set rgb 25 110 205 110  82' ; 'set rgb 26  72 180  72 110'
    'set rgb 27 245 155 155  55' ; 'set rgb 28 230 118 118  82' ; 'set rgb 29 210  82  82 110'

    'set gxout shaded'
    if (has_cld = 1)
      'set clevs 50 70 90' ; 'set ccols -1 21 22 23' ; 'd lcdc'
      'set clevs 50 70 90' ; 'set ccols -1 24 25 26' ; 'd mcdc'
      'set clevs 50 70 90' ; 'set ccols -1 27 28 29' ; 'd hcdc'
      rc = drawbdr(reg)
      rc = drawcld3()
      rc = drawfrm(left_txt, 'Low, Middle, and High Cloud Cover > 50%')
    else
      'set lev 800' ; 'set clevs 70 80 90' ; 'set ccols -1 21 22 23' ; 'd rhprs'
      'set lev 500' ; 'set clevs 70 80 90' ; 'set ccols -1 24 25 26' ; 'd rhprs'
      'set lev 300' ; 'set clevs 70 80 90' ; 'set ccols -1 27 28 29' ; 'd rhprs'
      rc = drawbdr(reg)
      rc = drawrh3()
      rc = drawfrm(left_txt, 'Relative Humidity > 70% at 800mb, 500mb, and 300mb')
    endif
    'gxprint 'outdir'/'reg'7.'fhr_tag'.png x960 y742 white'

*   =========================================================================
*   8) 700mb Vertical Velocity (mb/hr) — Orijinal COLA Stili
*   =========================================================================
    rc = setupmap(mpdset, reg)
    rc = drawbase(1)
    'set lev 700'

    'set rgb 21  36  88  96' ; 'set rgb 22  56 122 132' ; 'set rgb 23  80 162 178'
    'set rgb 24 118 202 222' ; 'set rgb 25 178 234 246'
    'set rgb 27 248 248 248'
    'set rgb 29 248 222 192' ; 'set rgb 30 232 192 146' ; 'set rgb 31 198 154 106'
    'set rgb 32 154 114  74' ; 'set rgb 33 110  78  48'

    'set gxout shaded'
    'set clevs -80 -60 -40 -20 -10 10 20 40 60 80'
    'set ccols 21 22 23 24 25 -1 29 30 31 32 33'
    'd vvel700'

    rc = drawbdr(reg)

    cols8 = '33 32 31 30 29 27 27 25 24 23 22 21'
    lbls8 = '80 60 40 20 10 0 -10 -20 -40 -60 -80'
    rc = drawqbar(cols8, lbls8, 12, 11, 0)
    rc = drawfrm(left_txt, '700mb Vertical Velocity (mb/hr)')
    'gxprint 'outdir'/'reg'8.'fhr_tag'.png x960 y742 white'

    r = r + 1
  endwhile

  'quit'
return

* ===========================================================================
* YARDIMCI FONKSIYONLAR (Tamami <= 8 karakter)
* ===========================================================================
function setupmap(mpdset, reg)
  'c'
  'set parea 0.03 10.97 0.45 8.47'
  'set mpvals off'
  gint = 10

  if (reg = 'euro')
    'set mproj nps'
    'set lon -75 105'
    'set lat 10 88'
    'set mpvals -17 45 25 70'
    gint = 5
  endif
  if (reg = 'na')
    'set mproj nps'
    'set lon 155 355'
    'set lat 5 88'
    'set mpvals 218 302 18 72'
  endif
  if (reg = 'sa')
    'set mproj scaled'
    'set lon 240 350'
    'set lat -57 14'
  endif
  if (reg = 'af')
    'set mproj scaled'
    'set lon -25 75'
    'set lat -38 25'
  endif
  if (reg = 'aus')
    'set mproj sps'
    'set lon 65 235'
    'set lat -82 15'
    'set mpvals 105 186 -56 -7'
  endif

  'set mpdset 'mpdset
  'set poli on'
  'set mpdraw off'
  'set xlab off'
  'set ylab off'
  'set frame off'
  'set grid on 5 91'
  'set xlint 'gint
  'set ylint 'gint
return 0

function getbox()
  'q gxinfo'
  l3 = sublin(result, 3)
  l4 = sublin(result, 4)
  xl = subwrd(l3, 4)
  xr = subwrd(l3, 6)
  yb = subwrd(l4, 4)
  yt = subwrd(l4, 6)
return xl' 'xr' 'yb' 'yt

function drawbase(topo_on)
  'set gxout shaded'
  'set clevs 0.5'
  'set ccols 93 94'
  'd landsfc'
  if (topo_on = 1)
    'set clevs 400 1000 1800 2800'
    'set ccols -1 95 96 97 99'
    'd topo'
  endif
return 0

function drawbdr(reg)
  'set mpdraw on'
  'set poli on'
  'set map 90 1 3'
  'set mpt 0 90 1 3'
  'set mpt 1 90 1 3'
  if (reg = 'na' | reg = 'aus')
    'set mpt 2 90 1 2'
  else
    'set mpt 2 off'
  endif
  'draw map'
  'set mpdraw off'
return 0

function drawfrm(ltxt, rtxt)
  'clear mask'
  box = getbox()
  xl = subwrd(box, 1)
  xr = subwrd(box, 2)
  yb = subwrd(box, 3)
  yt = subwrd(box, 4)
  ybar = math_format('%.3f', yb - 0.38)
  ymid = math_format('%.3f', yb - 0.19)

  'set line 98 1 1'
  'draw recf 'xl' 'ybar' 'xr' 'yb
  'set line 1 1 6'
  'draw rec 'xl' 'yb' 'xr' 'yt
  'draw rec 'xl' 'ybar' 'xr' 'yb

  'set strsiz 0.105 0.115'
  'set string 1 bl 4 0'
  'draw string 'math_format('%.3f', xl + 0.06)' 'math_format('%.3f', yb + 0.06)' wxmaps.net'

  'set strsiz 0.085 0.115'
  'set string 1 l 4 0'
  'draw string 'math_format('%.3f', xl + 0.07)' 'ymid' 'ltxt
  'set string 1 r 4 0'
  'draw string 'math_format('%.3f', xr - 0.07)' 'ymid' 'rtxt
return 0

function drawqbar(cols, lbls, nc, nl, blk_idx)
  'clear mask'
  box = getbox()
  cx = subwrd(box, 2)
  cy = subwrd(box, 4)

  pi = 3.14159265
  r_out = 1.42 ; r_col = 1.04 ; r_in = 0.42 ; r_lbl = 1.24

  pts = cx' 'cy
  k = 0
  while (k <= 18)
    a = (180 + k * 5) * pi / 180
    x = math_format('%.3f', cx + r_out * math_cos(a))
    y = math_format('%.3f', cy + r_out * math_sin(a))
    pts = pts' 'x' 'y
    k = k + 1
  endwhile
  'set line 0 1 1'
  'draw polyf 'pts

  da = 90 / nc
  i = 1
  while (i <= nc)
    c = subwrd(cols, i)
    a1 = 180 + (i - 1) * da
    a2 = 180 + i * da
    wpts = ''
    s = 0
    while (s <= 2)
      ar = (a1 + s * (a2 - a1) / 2) * pi / 180
      px = math_format('%.3f', cx + r_col * math_cos(ar))
      py = math_format('%.3f', cy + r_col * math_sin(ar))
      wpts = wpts' 'px' 'py
      s = s + 1
    endwhile
    s = 2
    while (s >= 0)
      ar = (a1 + s * (a2 - a1) / 2) * pi / 180
      px = math_format('%.3f', cx + r_in * math_cos(ar))
      py = math_format('%.3f', cy + r_in * math_sin(ar))
      wpts = wpts' 'px' 'py
      s = s - 1
    endwhile
    'set line 'c' 1 1'
    'draw polyf 'wpts
    i = i + 1
  endwhile

  if (blk_idx > 0)
    ba = (180 + blk_idx * da) * pi / 180
    bx1 = math_format('%.3f', cx + r_in * math_cos(ba))
    by1 = math_format('%.3f', cy + r_in * math_sin(ba))
    bx2 = math_format('%.3f', cx + (r_col + 0.05) * math_cos(ba))
    by2 = math_format('%.3f', cy + (r_col + 0.05) * math_sin(ba))
    'set line 1 1 7'
    'draw line 'bx1' 'by1' 'bx2' 'by2
  endif

  'set line 1 1 5'
  k = 0
  while (k < 18)
    a1 = (180 + k * 5) * pi / 180
    a2 = (180 + (k + 1) * 5) * pi / 180
    x1 = math_format('%.3f', cx + r_out * math_cos(a1))
    y1 = math_format('%.3f', cy + r_out * math_sin(a1))
    x2 = math_format('%.3f', cx + r_out * math_cos(a2))
    y2 = math_format('%.3f', cy + r_out * math_sin(a2))
    'draw line 'x1' 'y1' 'x2' 'y2
    k = k + 1
  endwhile

  'set strsiz 0.084 0.092'
  j = 1
  while (j <= nl)
    lb = subwrd(lbls, j)
    if (lb != '.')
      if (nl = nc)
        ang = 180 + (j - 0.5) * da
      else
        ang = 180 + j * da
      endif
      ar = ang * pi / 180
      tx = math_format('%.3f', cx + r_lbl * math_cos(ar))
      ty = math_format('%.3f', cy + r_lbl * math_sin(ar))
      rot = math_format('%.1f', ang - 180)
      'set string 1 c 4 'rot
      'draw string 'tx' 'ty' 'lb
    endif
    j = j + 1
  endwhile
return 0

function drawrh3()
  cols = '29 28 27 0 26 25 24 0 23 22 21'
  lbls = '90 . 70 . 90 . 70 . 90 . 70'
  rc = drawqbar(cols, lbls, 11, 11, 0)

  box = getbox()
  cx = subwrd(box, 2)
  cy = subwrd(box, 4)
  pi = 3.14159265 ; rm = 0.74
  'set strsiz 0.08 0.085'

  a1 = 192 * pi / 180
  'set string 1 c 4 12'
  'draw string 'math_format('%.3f', cx + rm * math_cos(a1))' 'math_format('%.3f', cy + rm * math_sin(a1))' 300mb'

  a2 = 225 * pi / 180
  'set string 1 c 4 45'
  'draw string 'math_format('%.3f', cx + rm * math_cos(a2))' 'math_format('%.3f', cy + rm * math_sin(a2))' 500mb'

  a3 = 258 * pi / 180
  'set string 1 c 4 78'
  'draw string 'math_format('%.3f', cx + rm * math_cos(a3))' 'math_format('%.3f', cy + rm * math_sin(a3))' 800mb'
return 0

function drawcld3()
  cols = '29 28 27 0 26 25 24 0 23 22 21'
  lbls = '90 . 50 . 90 . 50 . 90 . 50'
  rc = drawqbar(cols, lbls, 11, 11, 0)

  box = getbox()
  cx = subwrd(box, 2)
  cy = subwrd(box, 4)
  pi = 3.14159265 ; rm = 0.74
  'set strsiz 0.08 0.085'

  a1 = 192 * pi / 180
  'set string 1 c 4 12'
  'draw string 'math_format('%.3f', cx + rm * math_cos(a1))' 'math_format('%.3f', cy + rm * math_sin(a1))' HIGH'

  a2 = 225 * pi / 180
  'set string 1 c 4 45'
  'draw string 'math_format('%.3f', cx + rm * math_cos(a2))' 'math_format('%.3f', cy + rm * math_sin(a2))' MID'

  a3 = 258 * pi / 180
  'set string 1 c 4 78'
  'draw string 'math_format('%.3f', cx + rm * math_cos(a3))' 'math_format('%.3f', cy + rm * math_sin(a3))' LOW'
return 0
