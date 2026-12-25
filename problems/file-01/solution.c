#include <stdio.h>

int main(void) {
    FILE *f = fopen("bill.txt", "r");
    if (f == NULL) {
        return 0;
    }
    int x, count = 0, sum = 0;
    while (fscanf(f, "%d", &x) == 1) {
        count++;
        sum += x;
    }
    fclose(f);
    printf("%d %d\n", count, sum);
    return 0;
}
