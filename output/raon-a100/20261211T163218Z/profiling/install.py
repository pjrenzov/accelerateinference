"""Idempotent hooks for KRAFTON vLLM revision 7dcdc8a (patch installed package)."""
import ast, os, pathlib, shutil, sysconfig
root=pathlib.Path(sysconfig.get_paths()["purelib"])
patches={}
def patch(file, old, new):
    p=root/"vllm"/file
    s=patches.get(p,p.read_text())
    if new in s: return
    if s.count(old)!=1: raise RuntimeError(f"Unsupported fork at {file}: {old[:70]}")
    patches[p]=s.replace(old,new)

api="entrypoints/openai/chat_completion/serving.py"
patch(api,"        result = await self.render_chat_request(request)","""        import raon_profile as rp, time
        hdr = raw_request.headers if raw_request is not None else {}
        rid = hdr.get("x-request-id","")
        rp.emit("ingress",rid,session=hdr.get("x-profile-session","")[:16])
        t0 = time.monotonic_ns()
        result = await self.render_chat_request(request)
        rp.emit("render",rid,ms=(time.monotonic_ns()-t0)/1e6)""")
patch(api,"                    data = chunk.model_dump_json(exclude_unset=True)\n                    yield f\"data: {data}\\n\\n\"","""                    if choice_data.delta.content and not getattr(request, "_rp_first_content", False):
                        object.__setattr__(request, "_rp_first_content", True)
                        __import__("raon_profile").emit("content",request_id)
                    data = chunk.model_dump_json(exclude_unset=True)
                    yield f"data: {data}\\n\\n" """.rstrip())
chunk_anchor='                    if choice_data.delta.content and not getattr(request, "_rp_first_content", False):'
patch(api,chunk_anchor, '                    if choice_data.delta.content:\n                        __import__("raon_profile").emit("stream_chunk",request_id,tokens=len(output.token_ids))\n'+chunk_anchor)
f="v1/core/sched/scheduler.py"
cache_anchor="                if did_prefix_cache_lookup:\n                    self.kv_cache_manager.record_prefix_cache_stats("
patch(f,cache_anchor, '                if did_prefix_cache_lookup:\n                    __import__("raon_profile").emit("cache_lookup",request.request_id,eligible=request.num_tokens,hits=num_new_local_computed_tokens)\n                    self.kv_cache_manager.record_prefix_cache_stats(')
patch(f,"            self._enqueue_waiting_request(request)\n            self.requests[request.request_id] = request","""            __import__("raon_profile").emit("enqueue",request.request_id,input=request.num_prompt_tokens)
            self._enqueue_waiting_request(request)
            self.requests[request.request_id] = request""")
patch(f,"                if num_running >= self.max_num_running_reqs:\n                    break","""                if num_running >= self.max_num_running_reqs:
                    for pending in (*self.waiting,*self.skipped_waiting):
                        __import__("raon_profile").deferred(pending,"slots")
                    break""")
patch(f,"                if new_blocks is None:\n                    # The request cannot be scheduled.\n\n                    # NOTE: we need to untouch","""                if new_blocks is None:
                    __import__("raon_profile").deferred(request,"cache")
                    # The request cannot be scheduled.

                    # NOTE: we need to untouch""")
patch(f,'        with record_function_or_nullcontext("schedule: update_after_schedule"):', '''        __import__("raon_profile").scheduled(self,scheduler_output)
        with record_function_or_nullcontext("schedule: update_after_schedule"):''')
patch(f,"        self.finished_req_ids.add(request_id)","        __import__('raon_profile').finished(request)\n        self.finished_req_ids.add(request_id)")
patch(f,"        request.status = RequestStatus.PREEMPTED\n        request.num_computed_tokens = 0","        __import__('raon_profile').emit('preempt',request.request_id)\n        request.status = RequestStatus.PREEMPTED\n        request.num_computed_tokens = 0")
patch("v1/core/sched/output.py","    scheduled_encoder_input_stats: ScheduledEncoderInputStats | None = None","    raon_profile_step: str = ''\n    scheduled_encoder_input_stats: ScheduledEncoderInputStats | None = None")
patch("v1/worker/gpu_worker.py","        with self.annotate_profile(scheduler_output):","        with __import__('raon_profile').execute(scheduler_output.raon_profile_step), self.annotate_profile(scheduler_output):")
patch("entrypoints/openai/api_server.py","    return app\n","    __import__('raon_profile').routes(app)\n    return app\n")
for path,s in patches.items(): ast.parse(s)
shutil.copyfile(pathlib.Path(__file__).with_name("raon_profile.py"),root/"raon_profile.py")
shutil.copyfile(pathlib.Path(__file__).with_name("raon_deep.py"),root/"raon_deep.py")
shutil.copyfile(pathlib.Path(__file__).with_name("raon_macro.py"),root/"raon_macro.py")
for path,s in patches.items():
    backup=path.with_suffix(".pre-profile")
    if not backup.exists(): shutil.copy2(path,backup)
    tmp=path.with_suffix(".profile-tmp")
    tmp.write_text(s)
    os.replace(tmp,path)
print("Applied verified Raon profiling hooks:",len(patches))
