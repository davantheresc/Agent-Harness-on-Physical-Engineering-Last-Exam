package PLEWorkflow {
    action def <lifecycle> 'Engineering lifecycle' {
        in inputsReady : ScalarValues::Boolean;
        in releaseAccepted : ScalarValues::Boolean;
        action <frameNeed> 'Frame CONOPS and customer needs';
        merge <baselineMerge> 'Start or revisit baseline';
        action <baseline> 'Baseline inputs and assumptions';
        action <derive> 'Derive measurable requirements';
        decide <ready> 'Ready to build?';
        if inputsReady then plan;
        else clarify;
        action <clarify> 'Resolve gaps with requester';
        action <plan> 'Map requirements to pass conditions';
        action <architecture> 'Define behavior, interfaces and ownership';
        action <produce> 'Build, integrate and version deliverables';
        action <check> 'Verify and package evidence';
        action <review> 'Validate intended use and review exceptions';
        decide <releaseGate> 'Approved for handoff?';
        if releaseAccepted then handoff;
        else hold;
        action <hold> 'Hold release and log open items';
        action <handoff> 'Deliver files, evidence and limitations';
        action <closeout> 'Archive baseline and lessons';
        merge <endMerge> 'Close review';

        first start then frameNeed;
        first frameNeed then baselineMerge;
        first baselineMerge then baseline;
        first baseline then derive;
        first derive then ready;
        first clarify then baselineMerge;
        first plan then architecture;
        first architecture then produce;
        first produce then check;
        first check then review;
        first review then releaseGate;
        first handoff then closeout;
        first closeout then endMerge;
        first hold then endMerge;
        first endMerge then done;
    }

    action def <verificationView> 'Verification and disposition' {
        in hardChecksPass : ScalarValues::Boolean;
        in canRepair : ScalarValues::Boolean;
        in evidenceAccepted : ScalarValues::Boolean;
        action <checkPlan> 'Baseline checks and evidence paths';
        merge <runMerge> 'First check or recheck';
        action <run> 'Run independent checks';
        decide <pass> 'All hard checks pass?';
        if hardChecksPass then assess;
        else retry;
        decide <retry> 'One repair still allowed?';
        if canRepair then repair;
        else issueMerge;
        action <repair> 'Repair once and log change';
        action <assess> 'Review evidence and judgment calls';
        decide <judgment> 'Evidence acceptable?';
        if evidenceAccepted then evidence;
        else issueMerge;
        merge <issueMerge> 'Open exception';
        action <escalate> 'Hold and document blockers';
        action <evidence> 'Record results and recommend release';
        merge <verifyEnd> 'Record disposition';

        first start then checkPlan;
        first checkPlan then runMerge;
        first runMerge then run;
        first run then pass;
        first repair then runMerge;
        first assess then judgment;
        first issueMerge then escalate;
        first escalate then verifyEnd;
        first evidence then verifyEnd;
        first verifyEnd then done;
    }

    action def <uafView> 'UAF architecture steps for PLE' {
        action <scope> '0 · Plan scope and assessments';
        action <drivers> '1 · Capture drivers and concerns';
        action <capabilityPlan> '2 · Define strategy and capability gaps';
        action <ops> '3 · Describe operations and exchanges';
        action <serviceModel> '4 · Specify service contracts';
        action <resources> '5 · Allocate behavior to resources';
        action <people> '6 · Assign people and accountabilities';
        action <resilience> '7 · Model protection and resilience';
        action <portfolio> '8 · Prioritize projects and milestones';
        action <instances> '9 · Record actual resources and evidence';

        first start then scope;
        first scope then drivers;
        first drivers then capabilityPlan;
        first capabilityPlan then ops;
        first ops then serviceModel;
        first serviceModel then resources;
        first resources then people;
        first people then resilience;
        first resilience then portfolio;
        first portfolio then instances;
        first instances then done;
    }

    requirement <PLE_REQ_01> 'Hard requirement coverage' {
        doc /* Every controlling hard requirement has a source and revision,
               measurable acceptance criterion, check and evidence location. */
    }
    requirement <PLE_REQ_02> 'Evidence-backed disposition' {
        doc /* Failed, inconclusive, missing or unreviewed hard evidence
               blocks release. Record any repair and rerun affected checks. */
    }
    verification def <PLE_VC_01> 'Audit the verification plan' {
        objective { verify PLE_REQ_01; }
    }
    verification def <PLE_VC_02> 'Audit the release decision' {
        objective { verify PLE_REQ_02; }
    }
}
