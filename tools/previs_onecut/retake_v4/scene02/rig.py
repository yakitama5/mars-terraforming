"""Bの投げ、3人の握り、腕と槍の世界変換を撮影用リグに焼く。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from runners import *
import render
sc=bpy.context.scene
render.metal(sc)
folder=OUT/'motion01'
import throw
throw.bake(sc,folder)
sc.frame_set(720)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'cast.blend'),compress=False)
