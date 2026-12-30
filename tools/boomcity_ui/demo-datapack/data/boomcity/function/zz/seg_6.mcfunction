execute if score #t6 bc matches 20.. run return run function boomcity:zz/end {i:6}
scoreboard players set #live bc 1
execute store result storage boomcity:pop p6.t int 1 run scoreboard players get #t6 bc
function boomcity:zz/coin_text with storage boomcity:pop p6
scoreboard players add #t6 bc 1
