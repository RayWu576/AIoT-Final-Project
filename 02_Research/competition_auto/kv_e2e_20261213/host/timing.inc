proc hexread {p n} {
    set s [string toupper [string map {_ ""} [string trim [get_property INPUT_VALUE $p]]]]
    regsub {^(0X|[0-9]+'H)} $s {} s
    if {[string length $s]==4*$n && [regexp {^[01]+$} $s]} {
       set r ""
       for {set i 0} {$i<4*$n} {incr i 4} {
           scan [string range $s $i [expr {$i+3}]] %b nibble
           append r [format %X $nibble]
       }
       set s $r
    }
    if {![regexp {^[0-9A-F]+$} $s] || [string length $s]>$n} {error "Unexpected VIO word $p=$s"}
    return "[string repeat 0 [expr {$n-[string length $s]}]]$s"
}
proc val {p n} {scan [hexread $p $n] %x x;return $x}
proc set_out {pin v} {
    set_property OUTPUT_VALUE_RADIX HEX $pin
    set_property OUTPUT_VALUE [format %X $v] $pin
}
proc estimate {v pin tag} {
    # Host samples bracket two JTAG reads. Endpoints include USB latency.
    set a [clock microseconds]; refresh_hw_vio $v; set b [clock microseconds]
    set x [val $pin 8]
    after 2500
    set c [clock microseconds]; refresh_hw_vio $v; set d [clock microseconds]
    set y [val $pin 8]
    set delta [expr {($y-$x)&0xffffffff}]
    if {$delta<1000000 || ($c-$b)<2000000 || ($d-$a)>6000000} {error "Clock counter or time interval invalid"}
    set lo [expr {1.0e6*$delta/($d-$a)}]
    set hi [expr {1.0e6*$delta/($c-$b)}]
    set hz [expr {2.0e6*$delta/($d-$a+$c-$b)}]
    if {$lo<5000000 || $hi>100000000 || $hi>$lo*1.03} {error "Unreliable clock calibration $lo..$hi"}
    puts [format "CLOCK %s delta=%u min_us=%d max_us=%d estimated_hz=%.3f" $tag $delta [expr {$c-$b}] [expr {$d-$a}] $hz]
    flush stdout
    return $hz
}
proc check_word {s i arm} {
    if {![regexp {^[A-F0-9]{24}$} $s]} {error "Missing word"}
    scan [string range $s 0 7] %x head
    scan [string range $s 8 15] %x pre
    scan [string range $s 16 23] %x post
    set target [expr {$i*3+1+(($arm-($i%3)+3)%3)}]
    if {($head>>16)!=$target || (($head>>8)&3)!=$arm || (($head>>4)&15)!=($head&15) || ($head&15)>8 || ($head&0xf000)!=0 ||
        ($pre==0)!=($arm==0) || $post<1 || ($arm==2 && $post!=1)} {error "Invalid readback slot=$i arm=$arm s=$s"}
}
proc kv_measure {vio mode} {
    set n [expr {$mode eq "pilot" ? 256 : 7296}]
    foreach key {status info clock a b c echo reset full gap index} {
        set p($key) [kv_probe $vio e2e_$key]
        if {$key ni {reset full gap index}} {set_property INPUT_VALUE_RADIX HEX $p($key)}
    }
    set_out $p(reset) 1
    set_out $p(full) [expr {$mode eq "full"}]
    set_out $p(index) 0
    commit_hw_vio $vio
    after 30
    refresh_hw_vio $vio
    if {[hexread $p(status) 8] ne "E2100000"} {error "No fresh idle signature"}
    set hz [estimate $vio $p(clock) start]
    set gap [expr {round($hz/100.0)}]
    set_out $p(gap) $gap
    commit_hw_vio $vio
    after 30
    puts "E2E_START mode=$mode rows=$n gap_ticks=$gap"
    set_out $p(reset) 0
    commit_hw_vio $vio
    set prev -1
    set deadline [expr {[clock seconds]+60}]
    set logged -1
    while {1} {
        after 250
        refresh_hw_vio $vio
        set st [val $p(status) 8]
        set pending [hexread $p(info) 8]
        set done [expr {$st & 65535}]
        set state [expr {($st>>16)&15}]
        if {($st>>20)!=0xe21 || $state>4 || $done<$prev || $done>$n*3} {error "Wrong signature, progress or CPU fault: [format %08X $st] $pending"}
        if {$done>$prev} {set prev $done;set deadline [expr {[clock seconds]+60}]}
        if {[clock seconds]>$deadline} {error "No progress, trials=$done info=$pending"}
        if {$done/96>$logged} {puts "E2E_PROGRESS trials=$done info=$pending";flush stdout;set logged [expr {$done/96}]}
        if {$state==4} {
           if {$done!=$n*3} {error "Unexpected count $done"}
           break
        }
    }
    set hz2 [estimate $vio $p(clock) end]
    if {abs($hz2/$hz-1)>0.03} {error "Clock drift >3 percent"}
    for {set i 0} {$i<$n} {incr i} {
        set_out $p(index) $i
        commit_hw_vio $vio
        set good 0
        for {set retry 0} {$retry<4} {incr retry} {
            refresh_hw_vio $vio
            if {[val $p(echo) 4]==$i && [val $p(status) 8]==(0xe2140000|($n*3))} {
                set row {}
                foreach arm {0 1 2} key {a b c} {
                    set word [hexread $p($key) 24]
                    check_word $word $i $arm
                    lappend row $word
                }
                set good 1;break
            }
            after 3
        }
        if {!$good} {error "Read index mismatch at $i"}
        puts "E2E_ROW $i [join $row { }]"
        if {($i%128)==127} {flush stdout}
    }
    flush stdout
}
