package com.tristinbaker.defide.ui.promises

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import androidx.hilt.navigation.compose.hiltViewModel
import com.tristinbaker.defide.R
import com.tristinbaker.defide.data.db.user.entity.PromiseEntity
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PromisesScreen(
    onBack: () -> Unit,
    viewModel: PromisesViewModel = hiltViewModel(),
) {
    val promises by viewModel.promises.collectAsState()

    var showAddDialog by remember { mutableStateOf(false) }
    var pendingFulfilled by remember { mutableStateOf<PromiseEntity?>(null) }
    var pendingDelete by remember { mutableStateOf<PromiseEntity?>(null) }

    if (showAddDialog) {
        AddPromiseDialog(
            onDismiss = { showAddDialog = false },
            onAdd = { grace, penance ->
                viewModel.addPromise(grace, penance)
                showAddDialog = false
            },
        )
    }

    pendingFulfilled?.let { promise ->
        AlertDialog(
            onDismissRequest = { pendingFulfilled = null },
            title = { Text(stringResource(R.string.promise_fulfilled_title)) },
            text = { Text(stringResource(R.string.promise_fulfilled_text)) },
            confirmButton = {
                Button(onClick = {
                    viewModel.remove(promise)
                    pendingFulfilled = null
                }) { Text(stringResource(R.string.promise_mark_fulfilled)) }
            },
            dismissButton = {
                TextButton(onClick = { pendingFulfilled = null }) {
                    Text(stringResource(R.string.action_cancel))
                }
            },
        )
    }

    pendingDelete?.let { promise ->
        AlertDialog(
            onDismissRequest = { pendingDelete = null },
            title = { Text(stringResource(R.string.promise_delete_title)) },
            text = { Text(stringResource(R.string.promise_delete_text)) },
            confirmButton = {
                Button(
                    onClick = {
                        viewModel.remove(promise)
                        pendingDelete = null
                    },
                    colors = ButtonDefaults.buttonColors(containerColor = MaterialTheme.colorScheme.error),
                ) { Text(stringResource(R.string.action_delete)) }
            },
            dismissButton = {
                TextButton(onClick = { pendingDelete = null }) {
                    Text(stringResource(R.string.action_cancel))
                }
            },
        )
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text(stringResource(R.string.promises_title)) },
                navigationIcon = {
                    IconButton(onClick = onBack) {
                        Icon(Icons.AutoMirrored.Filled.ArrowBack, contentDescription = "Back")
                    }
                },
            )
        },
        floatingActionButton = {
            FloatingActionButton(onClick = { showAddDialog = true }) {
                Icon(Icons.Default.Add, contentDescription = stringResource(R.string.promise_add))
            }
        },
    ) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding),
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 88.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (promises.isEmpty()) {
                item {
                    Text(
                        stringResource(R.string.promises_empty),
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        modifier = Modifier.padding(vertical = 8.dp),
                    )
                }
            } else {
                items(promises, key = { it.id }) { promise ->
                    PromiseCard(
                        promise = promise,
                        onGraceReceived = { viewModel.markGraceReceived(promise) },
                        onPenanceFulfilled = { pendingFulfilled = promise },
                        onDelete = { pendingDelete = promise },
                    )
                }
            }
        }
    }
}

@Composable
private fun PromiseCard(
    promise: PromiseEntity,
    onGraceReceived: () -> Unit,
    onPenanceFulfilled: () -> Unit,
    onDelete: () -> Unit,
) {
    val graceReceived = promise.graceReceivedAt != null
    Card(
        modifier = Modifier.fillMaxWidth(),
        shape = RoundedCornerShape(16.dp),
        elevation = CardDefaults.cardElevation(defaultElevation = 3.dp),
        colors = CardDefaults.cardColors(
            containerColor = if (graceReceived) MaterialTheme.colorScheme.primaryContainer
            else MaterialTheme.colorScheme.surface,
        ),
    ) {
        Column(modifier = Modifier.padding(16.dp)) {
            Row(verticalAlignment = Alignment.Top) {
                Column(modifier = Modifier.weight(1f)) {
                    PromiseField(label = stringResource(R.string.promise_grace_label), text = promise.grace)
                    Spacer(Modifier.height(12.dp))
                    PromiseField(label = stringResource(R.string.promise_penance_label), text = promise.penance)
                }
                IconButton(onClick = onDelete) {
                    Icon(
                        Icons.Default.Delete,
                        contentDescription = stringResource(R.string.action_delete),
                        tint = MaterialTheme.colorScheme.onSurfaceVariant,
                    )
                }
            }
            Spacer(Modifier.height(12.dp))
            Text(
                text = promise.graceReceivedAt?.let { receivedAt ->
                    val dateStr = SimpleDateFormat("MMMM d, yyyy", Locale.getDefault()).format(Date(receivedAt))
                    stringResource(R.string.promise_received_on, dateStr)
                } ?: stringResource(R.string.promise_waiting),
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Spacer(Modifier.height(8.dp))
            if (graceReceived) {
                Button(onClick = onPenanceFulfilled, modifier = Modifier.fillMaxWidth()) {
                    Text(stringResource(R.string.promise_mark_fulfilled))
                }
            } else {
                OutlinedButton(onClick = onGraceReceived, modifier = Modifier.fillMaxWidth()) {
                    Text(stringResource(R.string.promise_mark_received))
                }
            }
        }
    }
}

@Composable
private fun PromiseField(label: String, text: String) {
    Text(
        text = label.uppercase(),
        style = MaterialTheme.typography.labelSmall,
        color = MaterialTheme.colorScheme.primary,
        letterSpacing = androidx.compose.ui.unit.TextUnit(1.5f, androidx.compose.ui.unit.TextUnitType.Sp),
    )
    Spacer(Modifier.height(4.dp))
    Text(text, style = MaterialTheme.typography.bodyLarge)
}

@Composable
private fun AddPromiseDialog(onDismiss: () -> Unit, onAdd: (grace: String, penance: String) -> Unit) {
    var grace by remember { mutableStateOf("") }
    var penance by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(R.string.promise_add)) },
        text = {
            Column {
                OutlinedTextField(
                    value = grace,
                    onValueChange = { grace = it },
                    label = { Text(stringResource(R.string.promise_grace_label)) },
                    placeholder = { Text(stringResource(R.string.promise_grace_hint)) },
                    modifier = Modifier.fillMaxWidth(),
                    maxLines = 3,
                )
                Spacer(Modifier.height(8.dp))
                OutlinedTextField(
                    value = penance,
                    onValueChange = { penance = it },
                    label = { Text(stringResource(R.string.promise_penance_label)) },
                    placeholder = { Text(stringResource(R.string.promise_penance_hint)) },
                    modifier = Modifier.fillMaxWidth(),
                    maxLines = 3,
                )
            }
        },
        confirmButton = {
            Button(
                onClick = { onAdd(grace, penance) },
                enabled = grace.isNotBlank() && penance.isNotBlank(),
            ) { Text(stringResource(R.string.promise_add)) }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text(stringResource(R.string.action_cancel)) }
        },
    )
}
