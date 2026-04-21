from ..ast import *
from ..ast.visitor.AbstractASTVisitor import AbstractASTVisitor
from ..compiler import *
from .CodeObject import CodeObject
from .instructions import *


class CodeGenerator(AbstractASTVisitor):
    def __init__(self):
        self.intRegCount = 0
        self.floatRegCount = 0
        self.intTempPrefix = "t"
        self.floatTempPrefix = "f"
        self.numCtrlStructs = 0

    def getIntRegCount(self):
        return self.intRegCount

    def getFloatRegCount(self):
        return self.floatRegCount

    def postprocessVarNode(self, node: VarNode) -> CodeObject:
        sym = node.getSymbol()

        co = CodeObject(sym)
        co.lval = True
        co.type = node.getType()

        return co

    def postprocessIntLitNode(self, node: IntLitNode) -> CodeObject:

        co = CodeObject()

        temp = self.generateTemp(Scope.Type.INT)
        val = node.getVal()
        # LI t2, 5
        co.code.append(Li(temp, val))
        co.temp = temp
        co.lval = False
        co.type = node.getType()

        return co

    def postprocessFloatLitNode(self, node: FloatLitNode) -> CodeObject:
        """
        This will look a lot like the int literal node above
        Minor difference: use FImm instead of Li
        """
        co = CodeObject()

        temp = self.generateTemp(Scope.Type.FLOAT)
        val = node.getVal()
        co.code.append(FImm(temp, val))
        co.temp = temp
        co.lval = False
        co.type = node.getType()

        return co

    def postprocessBinaryOpNode(
        self, node: BinaryOpNode, left: CodeObject, right: CodeObject
    ) -> CodeObject:
        """
        Step 0: Create new code object
        Step 1: Get code from left child and rvalify if needed
        Step 2: Add left code
        Step 3: Get code from right child and rvalify if needed
        Step 4: Add right code
        Step 5: Generate binary operation code using left/right's temps
        Step 6: Update code object's fields
        Step 7: Return it
        """

        co = CodeObject()

        lcode = self.rvalify(left) if left.lval else left
        rcode = self.rvalify(right) if right.lval else right
        co.code.extend(lcode.code + rcode.code)

        assert (
            lcode.type == rcode.type
            and lcode.type is not None
            and lcode.temp is not None
            and rcode.temp is not None
        )
        temp = self.generateTemp(lcode.type)
        args = {"src1": lcode.temp, "src2": rcode.temp, "dest": temp}
        isint = lcode.type == Scope.Type.INT
        match node.getOp():
            case BinaryOpNode.OpType.ADD:
                opcode = Add(**args) if isint else FAdd(**args)
            case BinaryOpNode.OpType.SUB:
                opcode = Sub(**args) if isint else FSub(**args)
            case BinaryOpNode.OpType.MUL:
                opcode = Mul(**args) if isint else FMul(**args)
            case BinaryOpNode.OpType.DIV:
                opcode = Div(**args) if isint else FDiv(**args)
        co.code.append(opcode)
        co.temp = temp
        co.lval = False
        co.type = node.getType()
        return co

    def postprocessUnaryOpNode(self, node: UnaryOpNode, expr: CodeObject) -> CodeObject:
        """
        Unary Op Node would be telling us to do -(expr)
        Step 1: Generate blank code object
        Step 2: Get code for expr and rvalify if necessary
        Step 3: Add expr code after rvalifying
        Step 4: Generate instruction to negate
        Step 5: Update temp/lval of resulting code object
        Step 6: Return it
        """

        co = CodeObject()  # Step 0

        if expr.lval:
            expr = self.rvalify(expr)

        co.code.extend(
            expr.code
        )  # Add in all the code required to get expr after rvalifying
        assert expr.temp is not None
        if expr.type == Scope.Type.INT:
            temp = self.generateTemp(Scope.Type.INT)
            co.code.append(Neg(src=expr.temp, dest=temp))

        elif expr.type == Scope.Type.FLOAT:
            temp = self.generateTemp(Scope.Type.FLOAT)
            co.code.append(FNeg(src=expr.temp, dest=temp))
        else:
            raise Exception("Non int/float type in unary op!")

        co.type = expr.type
        co.temp = temp
        co.lval = False

        return co

    def postprocessAssignNode(
        self, node: AssignNode, left: CodeObject, right: CodeObject
    ) -> CodeObject:
        co = CodeObject()

        assert left.isVar() and right.type == left.type and left.type is not None

        right = self.rvalify(right) if right.lval else right
        co.code.extend(right.code)
        temp = self.generateTemp(Scope.Type.INT)
        addr = self.generateAddrFromVariable(left)
        co.code.append(La(temp, addr))
        assert right.temp is not None
        args = {"src": right.temp, "baseAddress": temp, "offset": "0"}
        co.code.append(Sw(**args) if left.type == Scope.Type.INT else Fsw(**args))
        co.type = None
        co.lval = False
        co.temp = None
        return co

    def postprocessStatementListNode(
        self, node: StatementListNode, statements: list[CodeObject]
    ) -> CodeObject:
        co = CodeObject()

        for subcode in statements:
            co.code.extend(subcode.code)

        co.type = None
        return co

    def postprocessReadNode(self, node: ReadNode, var: CodeObject) -> CodeObject:

        co = CodeObject()

        assert var.isVar()

        if var.type is Scope.Type.INT:
            temp = self.generateTemp(var.type)
            co.code.append(GetI(temp))
            address = self.generateAddrFromVariable(var)
            temp2 = self.generateTemp(Scope.Type.INT)
            co.code.append(La(temp2, address))
            co.code.append(Sw(temp, temp2, "0"))

        elif var.type is Scope.Type.FLOAT:
            # put stuff here
            temp = self.generateTemp(var.type)
            co.code.append(GetF(temp))
            address = self.generateAddrFromVariable(var)
            temp2 = self.generateTemp(Scope.Type.INT)
            co.code.append(La(temp2, address))
            co.code.append(Fsw(temp, temp2, "0"))

        else:
            raise Exception("Bad type in read node")

        return co

    def postprocessWriteNode(self, node: WriteNode, expr: CodeObject) -> CodeObject:

        co = CodeObject()
        value = self.rvalify(expr) if expr.lval else expr
        assert value.temp is not None

        co.code.extend(value.code)
        if expr.type is Scope.Type.INT:
            co.code.append(PutI(value.temp))
        elif expr.type is Scope.Type.FLOAT:
            co.code.append(PutF(value.temp))
        elif expr.type is Scope.Type.STRING:
            co.code.append(PutS(value.temp))
        else:
            raise Exception("Void printing not allowed!")
        return co

    def postprocessReturnNode(
        self, node: ReturnNode, retExpr: CodeObject
    ) -> CodeObject:

        co = CodeObject()

        if retExpr.lval is True:
            retExpr = self.rvalify(retExpr)

        co.code.extend(retExpr.code)
        co.code.append(Halt())
        co.type = None
        return co

    def generateTemp(self, t: Scope.Type) -> str:

        if t == Scope.Type.INT:
            s = self.intTempPrefix + str(self.intRegCount)
            self.intRegCount += 1
            return s
        elif t == Scope.Type.FLOAT:
            s = self.floatTempPrefix + str(self.floatRegCount)
            self.floatRegCount += 1
            return s
        else:
            raise Exception("Generating temp for bad type")

    def rvalify(self, lco: CodeObject) -> CodeObject:

        assert lco.lval is True
        assert lco.isVar() is True

        co = CodeObject()

        address = self.generateAddrFromVariable(lco)
        temp1 = self.generateTemp(Scope.Type.INT)  # Addresses are always ints
        co.code.append(La(temp1, address))  # Load address (global only)

        if lco.type is Scope.Type.INT:
            temp2 = self.generateTemp(Scope.Type.INT)
            co.code.append(Lw(temp2, temp1, "0"))

        elif lco.type is Scope.Type.FLOAT:
            temp2 = self.generateTemp(Scope.Type.FLOAT)
            co.code.append(Flw(temp2, temp1, "0"))

        elif lco.type is Scope.Type.STRING:
            temp2 = temp1
        else:
            raise Exception("Bad type in rvalify!")

        co.type = lco.type
        co.lval = False
        co.temp = temp2

        return co

    def generateAddrFromVariable(self, lco: CodeObject) -> str:
        """
        Changed type to return string.
        This function is responsible for returning the string that has the address of the variable.
        Right now it can only handle global variables.
        For globals: addresses are raw hex, e.g. 0x20000000
        Locals will be a number relative to the frame pointer
        """

        assert lco.isVar() is True

        symbol = lco.getSTE()  # Get symbol from symbol table
        address = str(symbol.getAddress())  # Get address of variable

        return address

    def postprocessCondNode(
        self, node: CondNode, left: CodeObject, right: CodeObject
    ) -> CodeObject:
        """
        NEW:
        """
        node.setOp(node.getReversedOp(node.getOp()))  # Reverse comparison type
        assert left.type == right.type
        left = self.rvalify(left) if left.lval else left
        right = self.rvalify(right) if right.lval else right
        assert left.temp is not None and right.temp is not None
        isint = left.type == Scope.Type.INT
        float_temp = self.generateTemp(Scope.Type.INT)
        args = {"src1": left.temp, "src2": right.temp, "label": " "}
        float_args = {"src1": left.temp, "src2": right.temp, "dest": float_temp}
        two_step = {"src1": float_temp, "src2": "x0", "label": " "}
        match node.getOp():
            case CondNode.OpType.EQ:
                op = [Beq(**args)] if isint else [Feq(**float_args), Bne(**two_step)]
            case CondNode.OpType.NE:
                op = [Bne(**args)] if isint else [Feq(**float_args), Beq(**two_step)]
            case CondNode.OpType.GE:
                op = [Bge(**args)] if isint else [Flt(**float_args), Beq(**two_step)]

            case CondNode.OpType.GT:
                op = [Bgt(**args)] if isint else [Fle(**float_args), Beq(**two_step)]
            case CondNode.OpType.LE:
                op = [Ble(**args)] if isint else [Fle(**float_args), Bne(**two_step)]
            case CondNode.OpType.LT:
                op = [Blt(**args)] if isint else [Flt(**float_args), Bne(**two_step)]
        co = CodeObject()
        co.code.extend(left.code + right.code)
        co.code.extend(op)
        co.type = None
        co.lval = False
        co.temp = None
        return co

    def postprocessIfStatementNode(
        self,
        node: IfStatementNode,
        cond: CodeObject,
        tlist: CodeObject,
        elist: CodeObject | None,
    ) -> CodeObject:
        """
        NEW
        """
        self._incrnumCtrlStruct()
        labelnum = self._getnumCtrlStruct()

        co = CodeObject()
        else_label = self._generateElseLabel(labelnum)
        end_label = self._generateDoneLabel(labelnum)
        cond.code[-1].label = else_label
        co.code.extend(cond.code)
        co.code.extend(tlist.code)
        if elist is not None:
            co.code.append(J(end_label))
        co.code.append(Label(else_label))
        if elist is not None:
            co.code.extend(elist.code)
            co.code.append(Label(end_label))
        co.type = None
        co.lval = False
        co.temp = None
        return co

    def postprocessWhileNode(
        self, node: WhileNode, cond: CodeObject, wlist: CodeObject
    ) -> CodeObject:
        """
        NEW
        """
        self._incrnumCtrlStruct()
        labelnum = self._getnumCtrlStruct()
        co = CodeObject()
        loop_label = self._generateLoopLabel(labelnum)
        done_label = self._generateDoneLabel(labelnum)

        co.code.append(Label(loop_label))
        cond.code[-1].label = done_label

        co.code.extend(cond.code)
        co.code.extend(wlist.code)
        co.code.append(J(loop_label))
        co.code.append(Label(done_label))

        co.lval = False
        co.type = None
        co.temp = None

        return co

    # Here we should define functions that generate labels for conditionals and loops

    def _incrnumCtrlStruct(self):
        self.numCtrlStructs += 1

    def _getnumCtrlStruct(self) -> int:
        return self.numCtrlStructs

    def _generateThenLabel(self, num: int) -> str:
        return "then" + str(num)

    def _generateElseLabel(self, num: int) -> str:
        return "else" + str(num)

    def _generateLoopLabel(self, num: int) -> str:
        return "loop" + str(num)

    def _generateDoneLabel(self, num: int) -> str:
        return "done" + str(num)
