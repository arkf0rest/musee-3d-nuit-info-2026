export function futureModel(model, box, disc, ring) {
  const jade = '#488b85', ivory = '#e8d8ae', ink = '#344752', gold = '#c49a52';
  function person(x, z, size) {
    disc(x, .68*size, z, .1*size, .11*size, .14*size, 12, ivory);
    box(x, .37*size, z, .20*size, .42*size, .13*size, jade);
    for (const side of [-1,1]) box(x+side*.06*size,.09*size,z,.08*size,.22*size,.1*size,ink);
  }
  switch (model) {
    case 'pernicies':
      disc(0,.40,0,.24,.24,.72,16,ivory);
      ring(0,.40,.37,.22,.025,0,gold);
      for (const s of [-1,1]) {
        box(s*.46,.40,0,.48,.035,.43,ink);
        for(let i=0;i<4;i++) box(s*(.29+i*.11),.425,0,.012,.01,.42,gold);
      }
      break;
    case 'scire':
      disc(0,.18,0,.58,.40,.12,8,jade,'y');
      box(0,.30,0,.34,.12,.32,ink);
      for(let i=-3;i<=3;i++) for(const s of [-1,1]) box(i*.1,.26,s*.25,.025,.02,.22,gold);
      break;
    case 'apternasis':
      disc(0,.44,0,.52,.18,.19,20,jade);
      for(let i=0;i<8;i++) disc(-.4+i*.1,.57,.02,.075,.09+i*.013,.025,6,ivory);
      disc(-.6,.44,0,.22,.24,.04,3,jade);
      disc(.35,.47,.105,.032,.032,.02,8,ink);
      break;
    case 'samuel':
      box(0,.34,0,1.3,.07,.55,ivory);
      for(const s of [-1,1]) {
        box(s*.55,.16,0,.08,.32,.40,ink);
        box(s*.30,.56,-.1,.52,.31,.05,s<0?jade:ink);
      }
      break;
    case 'enquete':
      for(let i=0;i<7;i++) {
        const h=.14+i*.09;
        box((i-3)*.17,h/2,0,.12,h,.34,i%2?jade:gold);
      }
      break;
    case 'famille':
      box(-.48,.35,0,.12,.7,.13,ink);
      disc(-.48,.83,0,.38,.30,.34,10,jade);
      person(0,0,.87); person(.28,.11,.56); person(.52,-.03,.62);
      break;
    case 'recueil':
      for(let i=0;i<4;i++) {
        box(i%2*.09,.03+i*.105,0,.92,.055,.58,i%2?ink:jade);
        box(i%2*.09,.078+i*.105,0,.88,.045,.54,ivory);
      }
      break;
    case 'lune':
      box(0,.54,-.22,1.36,1.08,.06,ink);
      disc(.31,.82,-.16,.19,.19,.035,26,ivory);
      person(-.26,.07,.79);
      break;
    case 'veille':
      person(0,0,.91);
      for(let i=-3;i<=3;i++) box(i*.18,.48,.32,.034,.96,.034,ink);
      box(0,.97,.16,1.21,.06,.42,ink);
      disc(.26,.86,.37,.12,.07,.08,12,ivory);
      disc(.26,.86,.42,.045,.045,.02,12,jade);
      break;
  }
}
