// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
import "../src/AtomicExecutor.sol";
interface Vm {function expectRevert() external; }
contract ForkTest {
 Vm constant vm=Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
 address constant USDC=address(bytes20(hex"af88d065e77c8cc2239327c5edb3a432268e5831"));
 address constant WETH=address(bytes20(hex"82af49447d8a07e3bd95bd0d56f35241523fbab1"));
 address constant POOL=address(bytes20(hex"794a61358d6845594f94dc1db02a252b5b4814ad"));
 address constant SUSHI=address(bytes20(hex"1b02da8cb0d097eb8d57a175b88c7d8b47997506"));
 address constant CAMELOT=address(bytes20(hex"c873fecbd354f5a56e00e710b90ef4201db2448d"));
 function testRejectImpossibleProfit() public {
 require(block.chainid==42161,"Arbitrum fork required");
 AtomicExecutor e=new AtomicExecutor(POOL);
 e.allow(USDC,false,true);e.allow(WETH,false,true);e.allow(SUSHI,true,true);e.allow(CAMELOT,true,true);
 AtomicExecutor.Route memory r=AtomicExecutor.Route(USDC,WETH,SUSHI,CAMELOT,100e6,1,1e30,block.timestamp+60);
 uint beforeBalance=Token(USDC).balanceOf(address(e));
 vm.expectRevert();e.run(r);
 require(Token(USDC).balanceOf(address(e))==beforeBalance);
 }
}
