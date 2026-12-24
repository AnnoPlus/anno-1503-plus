/* Pairing runs in a windowless sibling process. Inherit only its request,
   reply and diagnostic handles. The game loop only polls the reply. */
static void release_handle(HANDLE *handle) {
    if (*handle && *handle != INVALID_HANDLE_VALUE)
        CloseHandle(*handle);
    *handle = NULL;
}
static void close_menu_worker(MenuDialog *worker) {
    if (worker->worker && WaitForSingleObject(worker->worker, 0) == WAIT_TIMEOUT)
        TerminateProcess(worker->worker, ERROR_CANCELLED);
    release_handle(&worker->worker);
    release_handle(&worker->results);
}
static bool start_menu_worker(MenuDialog *worker, const MenuRequest *request) {
    WCHAR path[MAX_PATH], directory[MAX_PATH];
    DWORD len = GetModuleFileNameW(NULL, directory, MAX_PATH);
    if (!len || len >= MAX_PATH) return false;
    WCHAR *tail = wcsrchr(directory, L'\\');
    if (!tail || tail-directory + 15 >= MAX_PATH) return false;
    *tail=0;
    swprintf(path,MAX_PATH,L"%ls\\PlusPair.exe",directory);
    SECURITY_ATTRIBUTES sa = {sizeof(sa),NULL,TRUE};
    HANDLE read_end=NULL, input=NULL, reply=NULL, result=NULL, discard=NULL;
    PROCESS_INFORMATION process={0};
    STARTUPINFOEXW info={0};
    SIZE_T size=0;
    bool ok=false, initialized=false;
    if (!CreatePipe(&read_end,&input,&sa,0) || !CreatePipe(&result,&reply,&sa,0) ||
        !SetHandleInformation(input,HANDLE_FLAG_INHERIT,0) ||
        !SetHandleInformation(result,HANDLE_FLAG_INHERIT,0)) goto cleanup;
    discard=CreateFileW(L"NUL",GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,&sa,
                        OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if (discard==INVALID_HANDLE_VALUE) goto cleanup;
    HANDLE inherit[]={read_end,reply,discard};
    InitializeProcThreadAttributeList(NULL,1,0,&size);
    info.lpAttributeList=HeapAlloc(GetProcessHeap(),0,size);
    if (!info.lpAttributeList || !InitializeProcThreadAttributeList(info.lpAttributeList,1,0,&size))
        goto cleanup;
    initialized=true;
    if (!UpdateProcThreadAttribute(info.lpAttributeList,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,
                                   inherit,sizeof(inherit),NULL,NULL)) goto cleanup;
    info.StartupInfo.cb=sizeof(info);
    info.StartupInfo.dwFlags=STARTF_USESTDHANDLES;
    info.StartupInfo.hStdInput=read_end;
    info.StartupInfo.hStdOutput=info.StartupInfo.hStdError=discard;
    MenuRequest message=*request;
    message.response=(uintptr_t)reply;
    DWORD sent=0;
    if (!WriteFile(input,&message,sizeof(message),&sent,NULL) || sent!=sizeof(message)) goto cleanup;
    release_handle(&input);
    if (!CreateProcessW(path,NULL,NULL,NULL,TRUE,EXTENDED_STARTUPINFO_PRESENT|CREATE_NO_WINDOW,
                        NULL,directory,&info.StartupInfo,&process)) goto cleanup;
    CloseHandle(process.hThread);
    worker->worker=process.hProcess;
    worker->results=result;
    result=NULL;
    ok=true;
cleanup:
    if (initialized) DeleteProcThreadAttributeList(info.lpAttributeList);
    if (info.lpAttributeList) HeapFree(GetProcessHeap(),0,info.lpAttributeList);
    release_handle(&read_end);
    release_handle(&input);
    release_handle(&reply);
    release_handle(&result);
    release_handle(&discard);
    return ok;
}
