// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
interface Token { function balanceOf(address) external view returns(uint); function approve(address,uint) external returns(bool); }
interface Pool { function flashLoanSimple(address,address,uint,bytes calldata,uint16) external; }
interface Router { function swapExactTokensForTokens(uint,uint,address[] calldata,address,uint) external returns(uint[] memory); }
contract AtomicExecutor {
 address public immutable owner; address public immutable pool;
 mapping(address=>bool) public routers; mapping(address=>bool) public tokens;
 bytes32 private pending; uint private baseline; bool private active;
 struct Route {address asset; address mid; address buy; address sell; uint amount; uint minBuy; uint minProfit; uint deadline;}
 constructor(address p){owner=msg.sender; require(p.code.length>0);pool=p;}
 function allow(address a,bool router,bool enabled) external {require(msg.sender==owner&&!active);require(a.code.length>0);if(router)routers[a]=enabled;else tokens[a]=enabled;}
 function approve(address t,address s,uint n) private { (bool ok,bytes memory d)=t.call(abi.encodeCall(Token.approve,(s,n)));require(ok&&(d.length==0||abi.decode(d,(bool)))); }
 function run(Route calldata r) external {require(msg.sender==owner&&!active);require(tokens[r.asset]&&tokens[r.mid]&&r.asset!=r.mid&&routers[r.buy]&&routers[r.sell]&&r.buy!=r.sell&&r.amount>0&&r.minBuy>0&&r.minProfit>0&&r.deadline>=block.timestamp);
 bytes memory data=abi.encode(r);baseline=Token(r.asset).balanceOf(address(this));active=true;pending=keccak256(data);
 Pool(pool).flashLoanSimple(address(this),r.asset,r.amount,data,0);
 require(pending==bytes32(0)&&Token(r.asset).balanceOf(address(this))>=baseline+r.minProfit);
 approve(r.asset,pool,0);active=false;
 }
 function executeOperation(address asset,uint amount,uint premium,address initiator,bytes calldata data) external returns(bool){
 require(active&&msg.sender==pool&&initiator==address(this)&&pending!=bytes32(0)&&pending==keccak256(data));pending=bytes32(0);
 Route memory r=abi.decode(data,(Route));require(asset==r.asset&&amount==r.amount&&Token(asset).balanceOf(address(this))==baseline+amount);
 uint midBefore=Token(r.mid).balanceOf(address(this));
 address[] memory path=new address[](2);path[0]=asset;path[1]=r.mid;
 approve(asset,r.buy,0);approve(asset,r.buy,amount);Router(r.buy).swapExactTokensForTokens(amount,r.minBuy,path,address(this),r.deadline);approve(asset,r.buy,0);
 uint received=Token(r.mid).balanceOf(address(this))-midBefore;require(received>=r.minBuy);
 path[0]=r.mid;path[1]=asset;approve(r.mid,r.sell,0);approve(r.mid,r.sell,received);Router(r.sell).swapExactTokensForTokens(received,amount+premium+r.minProfit,path,address(this),r.deadline);approve(r.mid,r.sell,0);
 require(Token(r.mid).balanceOf(address(this))==midBefore&&Token(asset).balanceOf(address(this))>=baseline+amount+premium+r.minProfit);
 approve(asset,pool,0);approve(asset,pool,amount+premium);return true;
 }
}
