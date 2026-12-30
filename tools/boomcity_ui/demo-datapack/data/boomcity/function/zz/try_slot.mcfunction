# keep the middle clear while a jackpot is playing
execute if score #t8 bc matches 0.. if score #p bc matches 2..3 run return 0
$execute if score #t$(i) bc matches 0.. run return 0
$function boomcity:zz/spawn {i:$(i)}
