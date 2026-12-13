"""Setup cues and explanations for practice-final skills."""

HINTS = {
    "ITR": "Write the momentum and position on separate lines. Which velocity is available after the momentum update?",
    "IMP": r"Draw the initial and final momentum vectors. For a change, place them tail to tail and use $\vec p_f-\vec p_i$.",
    "BUO": "Draw the vertical forces. Which volume determines the weight of the fluid displaced?",
    "SPR": "Trace which springs carry the same force and which move through the same extension.",
    "CIR": "Mark the center of the path and take inward as positive. Which actual forces have an inward component?",
    "COL": "Choose the colliding bodies as a system. Write separate momentum equations for each direction and check what the collision type allows you to conserve.",
    "NWT": "Find the acceleration of the whole group. Then draw a boundary through the contact in the question and list the forces on one side.",
    "WEP": "Name the system and compare its initial and final states. Identify which energy terms change and which external forces do work.",
    "SPE": "Choose the block as the system. Write the spring's work from the initial and final stretches, and add Earth's work if the motion is vertical.",
    "MTR": "Choose the crate as the system. List every force that does work over the displacement, including friction, and use the change in kinetic energy.",
    "EXT": "Mark the point where the force acts and the center of mass. Sketch their displacements separately before writing the energy equations.",
    "RKE": "Write separate terms for center-of-mass motion and rotation. Check what connects the two motions in this setup.",
    "TRQ": "Mark the axis and trace the line of action of each force. Use the perpendicular distance to that line and decide its turning direction.",
    "LAM": r"Draw $\vec r$ from the stated reference point. Which part of the motion or force is perpendicular to it?",
    "EQM": "Draw all the forces and pick a pivot that eliminates an unknown torque. You also need force balance.",
    "CLK": "Draw three states: just before impact, just after impact, and at the turning point. Identify the applicable principle separately for each interval.",
    "ATM": "Draw the allowed energy levels as horizontal lines. Compare the incoming energy with the gaps and distinguish an upward excitation from a downward emission.",
}

TAKEAWAYS = {
    "nwt.blocks": (
        r"The same acceleration applies to all three blocks. Block 3 alone has only one horizontal force, "
        r"so the 2–3 contact force is $m_3a$. Drawing the boundary around blocks 2 and 3 instead "
        r"gives $(m_2+m_3)a$, which is the force across the 1–2 contact."
    ),
    "nwt.blocks_friction": (
        r"Friction acts on every block. Block 2's push on block 3 must accelerate block 3 and also overcome "
        r"block 3's own friction: $F_{2\to3} = m_3 a + \mu_3 m_3 g$. When every block has the same $\mu_k$, "
        r"the friction terms cancel and the contact force equals the frictionless answer."
    ),
    "ext.jello_k": (
        r"The center-of-mass displacement belongs in $\Delta K_{\mathrm{trans}}$. The displacement of the "
        r"point where the hand pulls belongs in the external work. For a deformable object those distances can differ."
    ),
    "ext.jello_eint": (
        r"The hand's displacement determines the energy entering the system. The center-of-mass displacement "
        r"determines the increase in translational kinetic energy. Subtract that increase from the work "
        r"to obtain the energy going into internal changes."
    ),
    "clk.argument": (
        "The hinge can exert a large impulse during impact, but it has zero lever arm about the hinge. "
        "Angular momentum about that point carries you through the impact. During the swing, gravity changes "
        "angular momentum about the hinge, while the fixed hinge does zero work."
    ),
    "clk.equation": (
        "Use angular momentum about the hinge to find the angular speed just after impact. Use that speed "
        "as the initial condition for the swing. Starting the swing equation with the incoming object's "
        "kinetic energy skips the energy lost in the collision."
    ),
}
