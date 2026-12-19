extends RefCounted
# Shape budgets in mL measured in unposed body coordinates. One transfer cannot
# change the other receiving region, and the sum depends on Fat alone.
static func targets(model,options):
    var total=options.get("Fat",0.)
    var belt=options.get("Distribution",0.)
    var upper=options.get("ArmShare",0.)
    var male=model.begins_with("M")
    if total<0.:total*=.64
    var belly=360.*belt
    var arm=(215. if male else 120.)*upper
    return {"DepotBelly":650.*total+belly,"DepotArm":(335. if male else 190.)*total+arm,"DepotThigh":770.*total-belly-arm}

static func factor(key,options):return 1. if key=="" else options.get(key,0.)
static func solve(table,shift,options):
    var result={}
    for name in table:
        var amount=shift[name]
        if amount==0:
            result[name]=0.
            continue
        var a=0.
        var b=0.
        var c=table[name][2]
        for row in table[name][0]:a+=row[2]*factor(row[0],options)*factor(row[1],options)
        for row in table[name][1]:b+=row[1]*factor(row[0],options)
        var x=amount/a
        for j in 8:
            var slope=a+2.*b*x+3.*c*x*x
            if slope<=0.:break
            var diff=x*(a+x*(b+c*x))-amount
            if absf(diff)<.00001:break
            x-=diff/slope
        result[name]=x
    return result
