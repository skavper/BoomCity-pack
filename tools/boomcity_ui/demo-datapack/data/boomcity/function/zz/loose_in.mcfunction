$scoreboard players set #t$(i) bc 0
$data modify storage boomcity:pop p$(i) set value {i:$(i),k:"c",r:1,L:"",R:""}
$execute store result storage boomcity:pop p$(i).r int 1 run random value 1..2
data modify storage boomcity:pop at set value {}
$data modify storage boomcity:pop at.i set value $(i)
execute store result storage boomcity:pop at.n int 1 run random value 0..14
function boomcity:zz/pos2 with storage boomcity:pop at
