"""OR-tree search for a feasible timetable."""

from .or_node import OrNode
from core.assignment import Assignment
from .or_result import OrResult

class ORTreeSearch:

    def __init__(self, problem, checker, budget, rng=None) -> None:
        self.problem = problem
        self.checker = checker
        self.budget = budget
        self.root = None
        # Only used for random restarts; if we get one, we try the legal slots in a shuffled order.
        # No rng means the normal input order, exactly like before.
        self.rng = rng

    # Select the unassigned component that has the fewest legal slots left.
    def selectMRV(self, node: OrNode):
        best_component = None
        best_slots = None

        for component in self.problem.components:
            if component not in node.unassigned:
                continue

            slots = self.checker.legalSlots(component, node.assignment)

            if not slots:
                return component, []

            if best_slots is None or len(slots) < len(best_slots):
                best_component = component
                best_slots = slots

        return best_component, best_slots

    def expand(self,node: OrNode, component, legal_slots):
        for slot in legal_slots:
            child_assignment = node.assignment.copy()
            child_assignment.add(component, slot)

            child_unassigned = node.unassigned.copy()
            child_unassigned.remove(component)

            node.children.append(OrNode(child_assignment,child_unassigned))

    def search(self) -> OrResult:
        self.root = OrNode(Assignment(), set(self.problem.components))

        frontier: list[OrNode] = [self.root]

        while frontier:
            if self.budget.expired():
                return OrResult("TIMEOUT", None)

            node = frontier.pop()
            # One step pays for processing this node, including all its checks.
            # Keep TIMEOUT as the existing outcome for budget exhaustion.
            self.budget.consume()

            if not self.checker.isConsistent(node.assignment):
                node.status = "no"
                continue

            if not node.unassigned:
                if self.checker.isValid(node.assignment):
                    node.status = "yes"
                    return OrResult("SUCCESS", node.assignment)
                node.status = "no"
                continue

            component, slots = self.selectMRV(node)

            if component is None or not slots:
                node.status = "no"
                continue

            # Random restarts: Use the same legal slots, but try them in a different order.
            # so we can end up with a different valid starting timetable.
            if self.rng is not None:
                self.rng.shuffle(slots)

            self.expand(node,component,slots)

            # A stack pops the last item pushed, so push the first child last.
            for child in reversed(node.children):
                frontier.append(child)

        return OrResult("FAILURE", None)
