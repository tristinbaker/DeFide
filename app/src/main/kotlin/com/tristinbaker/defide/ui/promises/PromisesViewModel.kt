package com.tristinbaker.defide.ui.promises

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.tristinbaker.defide.data.db.user.dao.PromiseDao
import com.tristinbaker.defide.data.db.user.entity.PromiseEntity
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import java.util.UUID
import javax.inject.Inject

@HiltViewModel
class PromisesViewModel @Inject constructor(
    private val promiseDao: PromiseDao,
) : ViewModel() {

    val promises = promiseDao.getAll()
        .stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), emptyList())

    fun addPromise(grace: String, penance: String) {
        if (grace.isBlank() || penance.isBlank()) return
        viewModelScope.launch {
            promiseDao.insert(
                PromiseEntity(
                    id = UUID.randomUUID().toString(),
                    grace = grace.trim(),
                    penance = penance.trim(),
                    createdAt = System.currentTimeMillis(),
                    graceReceivedAt = null,
                )
            )
        }
    }

    fun markGraceReceived(promise: PromiseEntity) {
        viewModelScope.launch { promiseDao.markGraceReceived(promise.id, System.currentTimeMillis()) }
    }

    /** Removes a promise, either because its penance is fulfilled or the user no longer wants it. */
    fun remove(promise: PromiseEntity) {
        viewModelScope.launch { promiseDao.delete(promise.id) }
    }
}
