package DeviceTakeoffTrace {
    private import ScalarValues::*;

    part def TakeoffCategory {
        attribute categoryTotal : Integer;
        attribute itemRowCount : Integer;
    }

    part takeoffCategory : TakeoffCategory;

    requirement <DT_R1> reconciledCounts {
        doc /* The reported category quantity equals the itemized count. */
        subject category : TakeoffCategory;
        require constraint { category.categoryTotal == category.itemRowCount }
    }

    satisfy reconciledCounts by takeoffCategory;

    verification <DT_V1> checkCounts {
        subject checkedCategory : TakeoffCategory;
        objective { verify reconciledCounts; }
    }
}
