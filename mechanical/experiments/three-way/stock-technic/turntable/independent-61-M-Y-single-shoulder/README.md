# An integral axle head makes one pressure path, not an installed two-way stop

The existing M-off-axis two-crank fixture is unchanged. Isolated candidate: genuine molded-head 87083 middle axle at Y20.8 and a separate original 3713 spacing part at Y24. Reuse stock mesh from the pinned original c5835d heel inspection and original frame geometry.

With these particular projected pieces seated, the stock axle head, top crank, 3713 spacer and fixed front crossmember form three real negative-Y compression interfaces at the queried poses. Applying the opposite Y perturbation does not produce these same opposing contacts. The report does not certify that a second shoulder is actually fitted.

Triangle collisions also occur between the spacer and the diagonal in the proposed terminal assembly. Adding the spacer from above **after** the diagonal is in position intersects the diagonal. This negative witness matters even though a terminal relative pose can form a nominal load route. The reciprocal complete installation order, positive-Y capture, motor torque, real contact forces, and workpiece custody are not verified. No material deflection or on-device action.

Use the verified geometry inputs of [right-angle proof](../independent-61-M-right-angle/README.md) and the same original c5835d worktree:

    sha256sum -c SHA256SUMS
    QC_FROZEN=/real/dd9887f-worktree OPENBLAS_NUM_THREADS=1       python3 -B shoulder.py /verified/dock /verified/correction /verified/B65-FB-custody-geometry/audit.py /exact/c5835d | cmp - witness.json
